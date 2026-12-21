import functools
import hashlib
import math
import operator
import re
import shutil
import tomllib
from pathlib import Path


def identifier(value):
    if not re.fullmatch(r"[A-Za-z][A-Za-z_0-9]*", value):
        raise ValueError("unsafe identifier")
    return value


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load(config, character):
    root = config.resolve().parent
    cfg, c = (tomllib.loads(p.read_text("utf-8-sig")) for p in (config, character))
    for key in ("id", "prefix", "actor", "outfit"):
        identifier(c[key])
    if Path(c["source"]).suffix.lower() not in {".pmx", ".fbx"}:
        raise ValueError("expected PMX or FBX")
    for key in (
        "height",
        "units_per_metre",
        "hand_scale",
        "shoulder_scale",
        "vertical_scale",
        "skirt_scale",
    ):
        if not math.isfinite(c[key]) or c[key] <= 0:
            raise ValueError(key)
    for key in ("position", "rotation_degrees", "skin"):
        if len(c[key]) != 3 or not all(map(math.isfinite, c[key])):
            raise ValueError(key)
    if not all(type(v) == int and 0 <= v <= 255 for v in c["skin"]):
        raise ValueError("skin")
    if (
        len(c["shoes"]) != 2
        or len(c["shoe_modes"]) != 2
        or set(c["shoe_modes"]) - {"rigid", "fitted"}
    ):
        raise ValueError("shoe modes")
    for obj in c["clothing"] + c["hair"] + c["shoes"] + [c["head"], c["weapon"]]:
        if obj and obj not in functools.reduce(operator.iadd, c["parts"].values(), []):
            raise ValueError(f"unassigned {obj}")
    for look, parts in c.get("looks", {}).items():
        identifier(look)
        if not parts or set(parts) - c["parts"].keys():
            raise ValueError("invalid look")
    for name in c["parts"]:
        identifier(name)
    paths = {
        k: str((root / v).resolve()) for k, v in {**cfg["paths"], "source": c["source"]}.items()
    }
    paths["dotnet"] = shutil.which(cfg["paths"]["dotnet"]) or paths["dotnet"]
    return {
        "paths": paths,
        "character": c,
        "addons": cfg["addons"],
        "freeze": cfg.get("freeze", {}),
    }


def check(job, *keys):
    for k in set(keys) | job["freeze"].keys():
        p = Path(job["paths"][k])
        if not p.exists():
            raise FileNotFoundError(k)
        if k in job["freeze"] and digest(p) != job["freeze"][k]:
            raise ValueError(f"changed input {k}")
