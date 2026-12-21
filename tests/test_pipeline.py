import re
import struct
from pathlib import Path

import pytest

from celport import audit, config, geometry, morphs, textures, voice


def example():
    return config.load(Path("config.example.toml"), Path("examples/character.example.toml"))


def test_config():
    job = example()
    assert job["character"]["id"] == "example_character"
    with pytest.raises(ValueError):
        config.identifier("../escape")
    assert voice.rows(job["paths"]["localization"])[0]["zh_CN"] == "示例随从"
    with pytest.raises(ValueError):
        voice.plan(job["paths"])


def test_stems():
    assert voice.stem("Q" * 11, "T" * 14, 1).startswith("Q" * 11 + "_")
    assert voice.stem("Q" * 11, "T" * 16, 2) == "Q" * 10 + "_" + "T" * 15 + "_00000002_1"
    with pytest.raises(ValueError):
        voice.stem("Q", "T", 4096)


def test_pronunciation():
    assert voice.romanize("", "  ki   ku ") == "ki ku"
    with pytest.raises(ValueError):
        voice.romanize("", "12!")


def test_kana():
    pytest.importorskip("pykakasi")
    assert voice.romanize("あ").strip() == "a"


def test_frames():
    payload = struct.pack("<IiI", 2, 0, 16) + b"".join(
        struct.pack("<33f", x, *([0] * 32)) for x in (0.2, 0.3)
    )
    data = struct.pack("<III", 1, len(payload) + 16, 13) + re.sub(
        b"\0+", lambda m: struct.pack("<BH", 0, len(m[0])), payload
    )
    assert voice.validate_lip(data, 1) == 2
    with pytest.raises(ValueError):
        voice.validate_lip(data, 0.01)
    with pytest.raises(ValueError):
        voice.validate_lip(data[:-2], 1)


def test_seam():
    assert geometry.pair_ring([(0,), (1,)], [(1.1,), (0.1,)], 2) == [1, 0]
    with pytest.raises(ValueError):
        geometry.pair_ring([(0,), (1,)], [(0.1,), (0.2,)], 2)
    assert [geometry.smooth(x) for x in (-1, 0.5, 2)] == [0, 0.5, 1]


def test_tri():
    vertices = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
    encoded = morphs.encode(vertices, [(0, 1, 2)], [(0, 0), (1, 0), (0, 1)], {"Test": vertices})
    assert encoded[:8] == b"FRTRI003"
    assert struct.unpack_from("<8I", encoded, 8) == (3, 1, 0, 0, 0, 3, 1, 1)
    assert struct.unpack("<9h", encoded[-18:])[3] == 32767


def test_boundary():
    img = textures.paint(32, [1, 2, 3], [[0.5, 0.5, 0.4, 222, 100, 100]], [[0.5, 0.5]])
    assert img.getpixel((16, 16)) == (1, 2, 3)


def test_freeze(tmp_path):
    p = tmp_path / "sample.txt"
    p.write_text("a")
    job = {"paths": {"asset": str(p)}, "freeze": {"asset": config.digest(p)}}
    config.check(job)
    p.write_text("b")
    with pytest.raises(ValueError):
        config.check(job)
    assert audit.baseline(tmp_path) == {}
