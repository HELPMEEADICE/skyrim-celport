# skyrim-celport

[简体中文](README.zh-CN.md) · [Architecture](docs/architecture.md) · [Field notes](docs/pitfalls-and-lessons.md) · [QA](docs/qa-checklist.md)

[Experimental VRM agent V14](docs/vrm-agent-v14.md)

Config-driven Cel-shaded Anime Follower Porting Pipeline for Skyrim SE/AE (PMX/FBX → XPMSE + CBBE 2.0.3 → ESPFE + Decoupled Voice/LIP + Blank-Scene QA)

CelPort prepares local follower builds from authorized inputs. It separates reusable mesh, morph, audio and plugin checks from character-specific decisions. Version 0.1 is an experimental, template-based toolkit. The example exercises planning without game data. Real builds require a prepared rig, geometry labels, asset paths and plugin records. Output is a staging directory requiring review and packaging.

```mermaid
flowchart LR
  A[PMX or FBX] --> B[Audit and normalize]
  B --> C[XPMSE and CBBE rig]
  C --> D[NIF and face TRI]
  T[UV landmarks] --> E[BC7 DDS]
  P[Local templates] --> F[Main ESPFE]
  F --> G[Optional voice ESPFE]
  V[CSV and audio] --> G
  D --> Q[Blank scene QA]
  E --> Q
  F --> Q
  G --> Q
```

## Quick start

Use a checkout and Python 3.11+. These commands run from the repository root in PowerShell. Editable installation keeps the .NET project and Papyrus template reachable.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev,voice]"
.venv/Scripts/celport plan --with-voice
.venv/Scripts/python -m pytest -q
.venv/Scripts/ruff check src tests
dotnet build dotnet/CelPort.Mutagen
```

For actual builds use Windows, .NET 8 SDK, Blender with PyNifly, mmd_tools for PMX, texconv, a private MO2 directory, Skyrim SE/AE, CBBE 2.0.3 and XPMSE. Audio needs FFmpeg, LipGenerator and Fonix data. Compiled fragments require the CK compiler, flags and extracted script includes. See [external dependencies](THIRD_PARTY_NOTICES.md).

Copy both TOML files, fill in paths relative to the tool config, pin the skeleton digest and follow [the input contract](docs/architecture.md). Supply your own localization, placement and dialogue. The zero placement is a placeholder. Use a fresh run name for every full build.

```powershell
Copy-Item config.example.toml config.local.toml
Copy-Item examples/character.example.toml character.local.toml
# Edit both private files before continuing.
.venv/Scripts/celport audit --config config.local.toml --character character.local.toml --run survey
.venv/Scripts/celport all --config config.local.toml --character character.local.toml --run attempt
```

Add `--with-voice` to include speech. Individual stages share `build/<id>/<run>/`. Run them in order with the same name. Planning checks the schema without probing tools. Audit fingerprints MO2 and CBBE and reads placement. Geometry exports selected parts and facial deltas. Textures generate adjustable base maps. Main and voice rebuild separate plugins. QA checks frozen files, audits records and imports the binaries into a fresh scene.

## Release boundary

The exporter depends on local weights, materials, vertex order and addon versions. Verify NIF partitions, face assets, TRI ordering, shader behavior, paths, VMAD and SEQ before installing. The toolkit does not create a complete quest graph, FaceGen package or installer. No end-to-end in-game certification is claimed. Keep build folders private. Never point deployment tools at the entire staging directory.

Copyright (C) 2026 HELPMEEADICE · [AGPL-3.0-only](LICENSE) · [Notice](NOTICE) · [Contributing](CONTRIBUTING.md)

Independent project, provided without warranty. Supply authorized assets and check redistribution permissions separately.
