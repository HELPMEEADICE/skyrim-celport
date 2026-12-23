# VRM Agent V14

[Source](../experiments/v14) · [Local QA](qa-checklist.md)

This Windows research prototype is separate from the CelPort CLI. The public snapshot has only been tested offline. Full conversion requires local adapters and licensed reference data that are not distributed here.

## 离线验证 / Offline verification

From the repository root, use standard Python 3.11+ with assertions enabled. The replay uses temporary dummy files, requires no API access and checks parsing, combined failure reporting, recovery after regressions and repeated failures.

    python -B experiments/v14/tests.py

## 工作流程

1. new_run.py 创建独立目录，记录模板摘要并构建未调整肩宽的参照模型。
2. template/automap.py 与 shoulder_fit.py 根据源骨架映射权重、估计肩宽。attachments.py 根据颈部姿态拟合颈带，保持扣饰的刚性。jewelry_check.py 检查导出部件。
3. agent.py 负责请求模型、处理脚本修改和看图。supervisor.py 判断重复失败，recovery.py 保存检查点并回滚。learn.py 从有验收和压缩包摘要的本地历史中提取候选模块，不导入旧角色脚本。
4. 结合几何检查、动作、静态肩部形变和九张图决定是否打包。保留 usage.jsonl 与 cost.json 供本地审计。费用字段依赖网关，缺失时不能按免费理解。最终需在游戏内检查动画、换装与随从行为。

## Integration contract / 本地接入

Use a disposable VM. Model edits execute as Python. Windows restrictions and path checks alone cannot guarantee isolation. Restrict filesystem access, use a dedicated worker identity and restrict network egress to the approved model endpoint. Scripts, diagnostics and rendered images can reach the provider. Use only authorized inputs. API use can continue without a token budget.

Copy the v14 directory into a private workspace. Supply these **siblings** of v14 before attempting a real build.

- blind/ holds trusted local reference implementations and rig assets. The legacy layouts and symbol contracts are in template/pipeline.py, fixed.py, head.py and outfit.py. They execute parts of local helper scripts and expect compatible NIF tooling. A vanilla CelPort checkout does not supply these helpers.
- neck_agent/qa/ supplies keep.json and a trusted package.py accepting actor ID and display name as positional arguments. It must generate the matching ESP under the actor build folder within the QA copy. See release.py for staging and checks.
- Polish_n.dds is a user-supplied normal map.

The prototype expects Windows, pywin32, NumPy, SciPy, Pillow, OpenCV and the native tools required by those adapters. Configure CELPORT_API_BASE (HTTPS including /v1), CELPORT_MODEL (vision-capable chat completions), CELPORT_WORKER_SID (dedicated restricted SID) and optionally CELPORT_BLENDER (absolute executable path). Enter the API key at the terminal prompt. Never commit private runs or provider logs.

    python -B v14/new_run.py DemoActor "Demo Actor" ./private/input.vrm

Use a fresh ASCII letter-only actor ID. Inspect v14_DemoActor/ for logs, verdict and artifacts. Review external scripts and the endpoint before launching.

## Local observations / 本地实测范围

开发环境一次未见舞台服测试用了 20 次请求、702775 Token、3.56 网关 credit。三次构建、一次自动回滚、27 次查看图片，启动至打包无人介入。最终仍有模型生成的局部衣领参数。单独的颈饰回归中，扣件宽度由 1.965 恢复到源模型的 0.910。两次均未在游戏中验证。数据来自发布整理前的本地版本，不能用来预测其他服装的通过率和费用。
