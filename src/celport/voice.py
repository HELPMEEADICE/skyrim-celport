import csv
import math
import re
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

from .config import identifier


def rows(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def stem(q, t, info):
    identifier(q)
    identifier(t)
    if not 0 < info <= 4095:
        raise ValueError("local INFO outside ESL range")
    if len(q + t) > 25:
        q, t = q[:10], t[:15]
    return f"{q}_{t}_{info:08X}_1"


def romanize(text, override=""):
    if not override:
        from pykakasi import kakasi

        words = kakasi().convert(re.sub("[、。！？・…「」]", " ", text))
        override = " ".join(word["hepburn"] for word in words)
    result = " ".join(override.split())
    if not re.fullmatch("[a-zA-Z' ]+", result) or not re.search("[a-zA-Z]", result):
        raise ValueError("provide an ASCII pronunciation")
    return result


def validate_lip(raw, seconds):
    version, size, flags = struct.unpack_from("<3I", raw)
    if (version, flags) != (1, 13) or not 28 < size <= 64000000:
        raise ValueError("LIP header")
    buf = bytearray()
    stream = iter(raw[12:])
    for b in stream:
        if b:
            buf.append(b)
        else:
            lo, hi = next(stream, None), next(stream, None)
            if hi is None:
                raise ValueError("truncated run")
            run = lo + 256 * hi
            if not run:
                raise ValueError("empty run")
            buf.extend(bytes(run))
        if len(buf) > size - 16:
            raise ValueError("overflow")
    count, start, channels = struct.unpack_from("<IiI", buf)
    if channels != 16 or len(buf) != size - 16 or len(buf) != 12 + 132 * count:
        raise ValueError("LIP size")
    motion = set()
    for i, frame in enumerate(struct.iter_unpack("<33f", memoryview(buf)[12:])):
        if not all(map(math.isfinite, frame)):
            raise ValueError("nonfinite")
        if 0 <= start + i < seconds * 30 and max(frame[:16]) > 0.001:
            motion.add(frame[:16])
    if len(motion) < 2:
        raise ValueError("no varying speech in audio window")
    return count


def plan(paths):
    result = []
    seen = set()
    for row in rows(paths["dialogue"]):
        info = int(row["info"], 16)
        name = stem(row["quest"], row["topic"], info)
        if info in seen or not row["text"].strip():
            raise ValueError(name)
        seen.add(info)
        identifier(row["voice_type"])
        if row["fragment"]:
            identifier(row["fragment"])
        result.append(dict(row, info=info, name=name))
    if not result:
        raise ValueError("empty dialogue")
    return result


def render(paths, out, plugin, line):
    root = Path(paths["audio"])
    source = (root / line["audio"]).resolve()
    if not source.is_relative_to(root) or not source.is_file():
        raise ValueError("audio input")
    pronunciation = romanize(line["japanese"], line["romaji"])
    dest = out / "Sound" / "Voice" / plugin / line["voice_type"]
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        wav = work / "voice.wav"
        subprocess.run(
            [
                paths["ffmpeg"],
                "-nostdin",
                "-v",
                "error",
                "-i",
                source,
                "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11,apad=whole_dur=0.65",
                "-ac",
                "1",
                "-ar",
                "44100",
                "-c:a",
                "pcm_s16le",
                wav,
            ],
            check=True,
        )
        with wave.open(str(wav)) as w:
            duration = w.getnframes() / w.getframerate()
        for key, name in [("lip", "LipGenerator.exe"), ("fonix", "FonixData.cdf")]:
            shutil.copyfile(paths[key], work / name)
        original = wav.read_bytes()
        subprocess.run(
            [work / "LipGenerator.exe", wav.name, pronunciation, "-Language:USEnglish"],
            cwd=work,
            check=True,
        )
        lip = wav.with_suffix(".lip")
        validate_lip(lip.read_bytes(), duration)
        if wav.read_bytes() != original:
            raise ValueError("generator altered delivery audio")
        for f in (wav, lip):
            shutil.copyfile(f, dest / (line["name"] + f.suffix))
