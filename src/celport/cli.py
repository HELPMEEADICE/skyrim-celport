import argparse
import json
import subprocess
from pathlib import Path

from . import audit, textures, voice
from .config import check, load

ROOT = Path(__file__).resolve().parents[2]
STAGES = ("audit", "geometry", "textures", "main", "voice", "qa")


def save(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


def run(job, stage, out):
    p, c = job["paths"], job["character"]
    main = c["id"] + ".esp"
    extra = c["id"] + "_Voice.esp"
    project = ROOT / "dotnet" / "CelPort.Mutagen"

    def mutagen(*args):
        check(job, "dotnet")
        subprocess.run([p["dotnet"], "run", "--project", project, "--", *args], check=True)

    def blender():
        check(job, "blender")
        save(out / "job.json", job)
        subprocess.run(
            [
                p["blender"],
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python",
                Path(__file__).with_name("blender.py"),
                "--",
                stage,
                out / "job.json",
            ],
            check=True,
        )
        report = json.loads((out / (stage + ".json")).read_text("utf8"))
        if report["missing"]:
            raise ValueError(report["missing"])

    def plugin(name, options):
        check(job, "plugins")
        file = out / (stage + "-inputs.json")
        save(file, options)
        mutagen(stage, Path(p["plugins"]) / name, out / name, file)

    check(job)
    if stage == "audit":
        check(job, "source", "mo2", "skeleton", "cbbe", "plugins")
        save(out / "baseline.json", {key: audit.baseline(p[key]) for key in ("mo2", "cbbe")})
        mutagen("audit", Path(p["plugins"]) / main)
        blender()
    elif stage == "geometry":
        check(job, "source", "rig", "skeleton", "cbbe")
        if "skeleton" not in job["freeze"]:
            raise ValueError("pin skeleton SHA256")
        blender()
        save(out / "meshes.json", audit.verify(out, c["parts"]))
    elif stage == "textures":
        check(job, "texconv")
        textures.build(c, p["texconv"], out)
    elif stage == "main":
        check(job, "localization")
        names = {r["key"]: r["zh_CN"] for r in voice.rows(p["localization"])}
        plugin(
            main,
            {
                "actor": c["actor"],
                "outfit": c["outfit"],
                "inventory": c.get("inventory", False),
                "name": names["actor"],
                "position": c["position"],
            },
        )
    elif stage == "voice":
        check(job, "dialogue", "audio", "lip", "fonix", "ffmpeg")
        lines = voice.plan(p)
        for row in lines:
            voice.render(p, out, extra, row)
            action = row["fragment"]
            if action:
                check(job, "compiler", "includes", "flags")
                state = {
                    "Join": "Controller.SetFollower(speaker)",
                    "Leave": "Controller.DismissFollower(0, 0)",
                    "Wait": "Controller.FollowerWait()",
                    "Follow": "Controller.FollowerFollow()",
                    "Trade": "speaker.OpenInventory(False)",
                    "Favor": "speaker.SetDoingFavor(True)",
                }[action]
                script = f"TIF__{c['prefix']}_{action}"
                template = ROOT / "templates" / "papyrus" / "follower.psc.j2"
                src = out / (script + ".psc")
                src.write_text(
                    template.read_text("utf8")
                    .replace("{{script}}", script)
                    .replace("{{action}}", state),
                    encoding="utf8",
                )
                scripts = out / "Scripts"
                scripts.mkdir(exist_ok=True)
                subprocess.run(
                    [
                        p["compiler"],
                        src,
                        "-i=" + p["includes"],
                        "-f=" + p["flags"],
                        "-o=" + str(scripts),
                    ],
                    check=True,
                )
        plugin(extra, {"master": main, "lines": lines})
    elif stage == "qa":
        current = audit.verify(out, c["parts"])
        for key, value in json.loads((out / "meshes.json").read_text()).items():
            if current.get(key) != value:
                raise ValueError(f"changed {key}")
        mutagen("audit", out / main, *([out / extra] if (out / extra).exists() else []))
        if (out / "baseline.json").exists():
            for key, expected in json.loads((out / "baseline.json").read_text("utf8")).items():
                if audit.baseline(p[key]) != expected:
                    raise ValueError(f"baseline changed: {key}")
        blender()


def main():
    parser = argparse.ArgumentParser(description="CelPort local build stages")
    parser.add_argument("stage", choices=("plan", "all", *STAGES))
    parser.add_argument("--config", type=Path, default=Path("config.example.toml"))
    parser.add_argument("--character", type=Path, default=Path("examples/character.example.toml"))
    parser.add_argument("--run", default="local")
    parser.add_argument("--with-voice", action="store_true")
    args = parser.parse_args()
    job = load(args.config, args.character)
    from .config import identifier

    out = ROOT / "build" / job["character"]["id"] / identifier(args.run)
    stages = [s for s in STAGES if s != "voice" or args.with_voice]
    if args.stage == "plan":
        print(job["character"]["id"], " -> ".join(stages))
        return
    if not out.resolve().is_relative_to(ROOT):
        raise ValueError("output escape")
    out.mkdir(parents=True, exist_ok=args.stage != "all")
    for stage in stages if args.stage == "all" else [args.stage]:
        run(job, stage, out)


if __name__ == "__main__":
    main()
