# Release checklist / 验收清单

Keep evidence privately. Record the tool versions, asset revision, profile, run name, hashes and reviewer. Mark an untested item open.

## CLI gates

- [ ] Run audit, inspect imported objects, missing files, keys, bone counts and printed placement. Compare the target cell with the private template.
- [ ] Pin the skeleton SHA256. Confirm the template has the expected bone count. Inspect seam cardinality and active shape-key checks.
- [ ] Run main, optionally voice, then qa under the same run name. Check ESPFE flags, local references, collisions, main name round trip, voice-only NPC override and LIP activity.
- [ ] Verify the MO2 and CBBE baseline is unchanged. Confirm the saved geometry hashes match. Fresh Blender must import each selected NIF. Review front, side and back for each look. Workbench renders are geometry previews.

## Independent acceptance

- [ ] Independently decode final NIF, DDS, TRI and plugin records. Confirm partitions, skin transforms, texture paths, HDPT, FaceGeom, FaceTint and vertex order. Replay blinks, all phonemes, emotions and body weight changes.
- [ ] Check 26/40/40 interfaces for continuous positions, normals and weights. Sample BC7 mip 0–4. Target each RGB channel difference below 3/255. Inspect neutral, warm and grazing light with Community Shaders off and on.
- [ ] Compare body weights 0/50/100 at rest, sitting, stepping and gripping. Check both shoes, ground height, skirt clearance, hand scale, item sockets, first-person wrists and outline fade.
- [ ] Derive audio paths from final records. Check subtitles, measured LUFS, peaks, lip onset and release, VMAD property bindings, compiled fragments and startup SEQ. Check shared CELL records with every enabled follower.
- [ ] Install only reviewed files in an isolated MO2 profile. Start a new save with the main alone, verify placement, recruitment, inventory and dismissal. Repeat with voice enabled on a separate test save. Exercise wait, follow, trade, favor, full party, rehire, transitions and save/reload.
- [ ] Recheck in a combined load order. Compare frozen main hashes before and after adding voice. Record which runtime variants actually passed. Keep all screenshots, reports and outputs private.

## 中文复核

先记录工具与资源版本，按阶段核对只读基线、网格、形态、插件和语音。空场景导入最终二进制，逐套检查正侧背三视图，再做多光照、三档体重、坐姿、跨步和持握复验。独立解码 DDS、TRI 和插件，按[避坑手册](pitfalls-and-lessons.md)检查接口、命名与脚本。隔离配置下分别实测主包、带语音和多随从并发，记录新档、存读档与招募状态变化。未测项保持待验。
