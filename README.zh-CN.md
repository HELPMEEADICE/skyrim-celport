# skyrim-celport

[English](README.md) · [架构和输入约定](docs/architecture.md) · [实战避坑](docs/pitfalls-and-lessons.md) · [验收清单](docs/qa-checklist.md)

[VRM Agent V14](docs/vrm-agent-v14.md)

面向 Skyrim SE/AE 的配置驱动三渲二独立随从移植管线。PMX/FBX → XPMSE + CBBE 2.0.3 → ESPFE + 独立语音与口型 + 空场景回读。

CelPort 把角色差异放进私有配置，复用网格、表情、音频和插件检查。0.1 版是实验性模板工具。示例无需游戏数据即可预览流程。实际构建需要准备骨架、网格标记、资源路径和插件记录，暂存结果还需验收和打包。

```mermaid
flowchart LR
  A[PMX 或 FBX] --> B[审计与归一化]
  B --> C[XPMSE 与 CBBE 绑定]
  C --> D[NIF 与面部 TRI]
  T[UV 地标] --> E[BC7 DDS]
  P[私有插件模板] --> F[主 ESPFE]
  F --> G[可选语音 ESPFE]
  V[台词表与音频] --> G
  D --> Q[空场景验收]
  E --> Q
  F --> Q
  G --> Q
```

## 快速上手

使用 Python 3.11 或更高版本，在仓库根目录用 PowerShell 执行。可编辑安装会保留对 .NET 工程和 Papyrus 模板的访问。

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev,voice]"
.venv/Scripts/celport plan --with-voice
.venv/Scripts/python -m pytest -q
.venv/Scripts/ruff check src tests
dotnet build dotnet/CelPort.Mutagen
```

实际构建需要 Windows、.NET 8 SDK、Blender、PyNifly、PMX 所需的 mmd_tools、texconv、私有 MO2 目录、Skyrim SE/AE、CBBE 2.0.3 和 XPMSE。语音阶段另需 FFmpeg、LipGenerator 和 Fonix 数据。编译交互片段还需 CK 编译器、标志文件及解压后的脚本源码。详见[外部依赖](THIRD_PARTY_NOTICES.md)。

复制两份配置。所有相对输入路径以工具配置所在目录为基准。填入骨架 SHA256，按[输入约定](docs/architecture.md)准备模板、映射、汉化、落点和台词。零坐标仅作占位。每次完整构建使用新名称。

```powershell
Copy-Item config.example.toml config.local.toml
Copy-Item examples/character.example.toml character.local.toml
# 先编辑两份私有配置
.venv/Scripts/celport audit --config config.local.toml --character character.local.toml --run survey
.venv/Scripts/celport all --config config.local.toml --character character.local.toml --run attempt
```

完整构建加 `--with-voice` 启用语音。分阶段执行时沿用同一运行名，共享 `build/<id>/<run>/`。plan 仅检查配置结构。audit 记录 MO2 和 CBBE 基线并读取落点。geometry 导出分件和脸部形变。textures 生成可调底图。main 和 voice 分别重建插件。qa 校验冻结文件、插件记录，并在新场景导入成品。

## 发布边界

导出结果依赖本地权重、材质、顶点顺序和插件版本。安装前需复核 NIF 分区、脸部资源、TRI 顶点顺序、着色、路径、VMAD 和 SEQ。当前版本不会自动创建完整任务图、FaceGen 包或安装器，尚未完成通用版全链路实机验收。暂存目录含私有信息，请勿整体部署或分享。

Copyright (C) 2026 HELPMEEADICE · [AGPL-3.0-only](LICENSE) · [声明](NOTICE) · [贡献指南](CONTRIBUTING.md)

本项目独立开发，不提供担保。请自备有权使用的资产，另行确认再分发权限。
