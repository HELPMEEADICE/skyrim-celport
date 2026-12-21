# Build contract / 构建约定

```mermaid
flowchart TD
  A[Private config] --> B[Source inventory and hashes]
  B --> C[Prepared rig and mapped shapes]
  C --> D[Part NIFs and head TRI]
  B --> E[Main template]
  E --> F[NPC outfit inventory placement]
  F --> G[Voice override limited to VTCK]
  H[Private dialogue CSV] --> I[WAV LIP and optional fragments]
  H --> G
  D --> J[Fresh Blender process]
  F --> K[Mutagen readback]
  G --> K
  I --> L[Manual path and game checks]
  J --> L
  K --> L
```

## Local inputs

Use the repository checkout. Copy examples to ignored local files. All paths including the source resolve next to the tools TOML. Use forward slashes or TOML literal strings. The two addon names are Blender module IDs. Enable the correct installed versions. A factory-started process must be able to find them. Use a separate read-only reference profile. Hashing every relevant mod file can take time.

1. Record the approved skeleton SHA256 under `freeze.skeleton`. Other file keys such as `rig` may also be pinned. Audit fingerprints the CBBE and MO2 trees. Keep a separate copy of the exact CBBE 2.0.3 topology inside your local rig. The external skeleton is the hash reference. The template armature is the export reference. Verify their correspondence independently.
2. Create a trusted Blender template with identity transforms, the configured armature, body, hands, feet, any prepared replacements and PyNifly materials. Names resolve exactly. Existing objects win name collisions when Blender adds numeric suffixes. Use unique names and inspect the inventory. The source import is normalized from the full vertical extent. Remove hidden outliers first.
3. Map source vertex groups with `bones`. Supply existing skin weights, partitions and face UVs. Use `CP_Shoulder`, `CP_Skirt`, `CP_Compress`, `CP_NeckLift` as masks. Mark matched seam vertices with `CP_neck`, `CP_wrist`, `CP_ankle` on both meshes. The first mesh is authoritative. Use `CP_Palm` from zero to one and `CP_Rigid_<bone>` for straight limbs, excluding `CP_Knee`. A rigid shoe object receives one configured bone. For paired shoes on different feet use separate preweighted pieces in fitted mode. Add optional weapon objects to parts.
4. Each morph maps source shape-key names to coefficients. Split UV seams and triangulate before export. Add zero-free expression recipes as needed. The TRI writer assumes identical NIF vertex order and coordinate space. Confirm by reading back the exported mesh before release. A changed index map requires remapping.
5. Map object names to ordered template material names under `materials`. Set `outline` entries to width and a single-sided ink material. Paint rows use normalized UV, relative radius and RGB. Lock rows use UV pairs. Use sufficient samples across the entire seam. Base maps are procedural starting points. Supply head maps and verify DDS paths and model-space normals separately.
6. Provide an inline UTF-8 light plugin named `<id>.esp` with one matching actor, outfit and placed reference, correct cell and all asset links. The main stage updates name, DOFT and position. Optional inventory adds missing outfit entries to CNTO. Verify that items are valid inventory records. Existing inventory is retained. The localization CSV uses the key `actor`.
7. Optional `<id>_Voice.esp` must already depend on the main, contain exactly one NPC override, a local VTYP and local quests, topics and INFOs. Each row names quest and topic EditorIDs, local hexadecimal INFO, voice type EditorID, relative audio filename, Japanese text or an ASCII reading, optional Mutagen emotion name, translated subtitle and optional fragment. Use one response numbered 1 per INFO. Use Join, Leave, Wait, Follow, Trade or Favor. Bind the generated script name, Controller property and Fragment_0 in VMAD yourself. Supply conditions, aliases and SEQ. Rebuilding syncs the actor from the main and restores only the voice link.
8. QA reads the binaries again. The conflict scanner is conservative about shared overrides. Pass main files before their voice files to `dotnet run --project dotnet/CelPort.Mutagen -- audit <files...>`. Review intentional shared CELL records by comparing payloads and placed children separately. Only deploy individually reviewed game files at the paths referenced by the plugins.

## 中文操作要点

工具配置决定全部相对输入路径。骨架哈希锁定外部参考，实际导出使用私有场景内的绑定骨架，两者需人工核对层级和姿态。先按源模型清单准备同名分件、权重、分区和材质。场景已有对象会优先占用名称，导入时注意自动后缀。接缝数组首项提供基准点。掌根遮罩从腕到掌逐渐升高，直段单骨区排除膝区。双脚分属不同骨骼时保留预绑权重。按面部分裂后的顶点顺序制作形态，并核对导出坐标系。

私有插件模板负责完整记录、资源链接和任务图。主插件按 EditorID 定位 NPC 与套装，仅移动同一 CELL 内的唯一放置引用。语音插件先同步主 NPC，再单独替换音色。每行使用十六进制本地 INFO、响应号 1 和私有音频相对路径。手工绑定 VMAD、Controller、条件和 SEQ。按主包在前的顺序执行联合检查，逐项核对共享的 CELL 和子引用。仅部署验收通过的文件。
