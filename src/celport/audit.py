from pathlib import Path

from .config import digest


def baseline(root):
    return {
        p.relative_to(root).as_posix(): digest(p)
        for p in sorted(Path(root).rglob("*"))
        if p.is_file() and p.suffix.lower() in {".esp", ".esl", ".esm", ".nif", ".tri", ".dds"}
    }


def verify(out, parts):
    for name in parts:
        path = out / (name + ".nif")
        with path.open("rb") as f:
            if not f.read(40).startswith(b"Gamebryo File Format"):
                raise ValueError(name)
    if (out / "head.tri").read_bytes()[:8] != b"FRTRI003":
        raise ValueError("TRI header")
    return baseline(out)
