# T54 · Astra R2.2.1 运行清单

**NOT FOR FABRICATION · 2026-12-12 UTC · 已从 8b404b7 续跑交审，T55 待 lead 复核**

[任务书](../astra-r2.2.1-brief.md) · [执行单](../handoffs/astra-r2.2.1.md) · [补充要求](../requirements-r2.2.1.md) · [交付报告](../astra-round2.2.1.md) · [可编辑工程](../../hardware/assembly/round2.2.1/README.md) · [校验表](../../hardware/assembly/round2.2.1/results/archive.json)

## 同一会话的两段运行

| 核验项 | 记录 |
|---|---|
| 角色与实际渠道 | T54 Astra，Codex CLI 0.177.3，codex_exec，provider openai。原 6.3 会话两次 exec resume，未另开会话或转派 |
| 实际模型与档位 | `gpt-6.3-astra` / `xhigh`，按 session_meta、turn_context、thread.started 和进程参数核对 |
| 认证与权限 | `codex login status` 返回 Logged in using ChatGPT。approval_policy never，danger-full-access。无认证凭证入库 |
| session / thread | `01a26861-a637-7242-907d-83f1296454a2`，会话始于 03:52:39.749 |
| worktree / branch | `/home/ubuntu/hajivili-astra-r2.1` / `astra/r2.2.1`。恢复时 `git status -sb` 仅显示分支名 |
| 首段 | 起始 HEAD `48fcd6d3f5ca87a8832b30ee89dd341835b193cc`，turn `01a26902-d90c-7bc2-8858-7753af574b23`，06:48:44.092 开始，约 06:50 触及用量上限即停止，外层退出码 1 |
| WIP | 06:51:44 保存 `8b404b72705610c0aeb6b0c5e04e52357e3c738a`，含 lineage.py、emblem.py、structure.json 与首段日志。[首段模型记录](raw/codex-astra-r2.2.1-63-xhigh.model.json) · [首段原始事件含 turn.failed](raw/codex-astra-r2.2.1-63-xhigh.jsonl) |
| 恢复 | 09:23:07.939 从以上 WIP 继续，turn `01a26990-33e3-74d0-942d-06d8fb94eda4`。沿用已保存的三组原始曲线和结构比对。再次回读机械 STEP，结构记录一致 |
| 分支提交 | 09:28:01 图层检查点 `09f3974aa7b32145357468ddddca42964fa5cac5`。09:41:03 完整工程 `60e7c6c03833f7f70faa75a1557ef70ad38340fa`。清单与日志另提交同一分支 |
| 复核与退出码 | 09:41:06 工程复核结束。完整重建、落盘 SVG 与 CAD 回读、两次离线浏览器回归、归档及仓库检查均为 0。恢复段外层 Codex CLI 退出码 **0**（lead 启动器记录；2026-12-12 09:41 UTC 结束） |
| 范围 | 仅提交 astra/r2.2.1。未合并，未推送。main 的 `5c9d9b4` 也更新了 T54 恢复行。只读 merge-tree 预检显示 docs/task-board.md 的 T54 行冲突，本分支已保留 09:23 续跑事实并更新到 REVIEW。未改 main |

## 命令与证据

[恢复模型、完整 argv、输入指纹](raw/codex-astra-r2.2.1-63-xhigh-resume.model.json) · [原始事件](raw/codex-astra-r2.2.1-63-xhigh-resume.jsonl) · [工程与浏览器日志](raw/codex-astra-r2.2.1-63-xhigh-resume.engineering.log) · [分支、归档与测试日志](raw/codex-astra-r2.2.1-63-xhigh-resume.checks.log)

两次均使用下列会话、模型与档位。恢复命令的最后一个实参为用户恢复指令全文，见模型记录 cli_argv 最后一项。

```bash
codex exec resume 01a26861-a637-7242-907d-83f1296454a2 \
  -m gpt-6.3-astra -c model_reasoning_effort=xhigh \
  --dangerously-bypass-approvals-and-sandbox --dangerously-bypass-hook-trust --json \
  -o /home/ubuntu/hajivili-runs/codex-astra-r2.2.1-63-final-resume.txt "$T54_RESUME_PROMPT"
```

首段原始日志在 `/home/ubuntu/hajivili-runs/raw/codex-astra-r2.2.1-63-xhigh.jsonl`。恢复段为同目录 `codex-astra-r2.2.1-63-xhigh-resume.jsonl`，仓库收录从 thread.started 到工程提交与测试的 item_78 完成事件，连续 146 条 JSON 原行，444323 字节，SHA-256 为 `a7a1fa48f749ebd8700bb3df0a5f6663972ca019826e2d4f7b074446d7e11fd3`。启动时的两条 error 为 hook 开关提示。该截点早于会话最终退出。

在 [T54 目录](../../hardware/assembly/round2.2.1/README.md) 分阶段生成，再在空缓存执行完整重建。以下命令中的临时路径为本次环境。

```bash
export PYTHON=/tmp/hajivili-codex-r1-venv/bin/python
export PYTHONPATH=/tmp/r22-deps:/tmp/r21-deps
export OPENBLAS_NUM_THREADS=1
T54_CACHE=/tmp/hajivili-t54-recheck bash -x ./rebuild.sh
"$PYTHON" -u inspect_layers.py
"$PYTHON" -u verify.py --record
"$PYTHON" -u verify.py
env -u PYTHONPATH CHROMIUM=$(echo ~/.cache/ms-playwright/chromium-1254/*/chrome) python3 -u check_browser.py
```

## 纠正与复核

1. 首轮图层检查 item_26 暴露清理导入后丢失的间接引用，已显式导入品牌配置和曲线模块。item_28 用四位小数直接比较，遇到 STEP 舍入边界。改为每边五点双向采样与一对一匹配。早期两次失败和修正后的日志均保留。item_44、45 的非零值来自探查未生成的日志及不存在的临时目录。
2. 空缓存重建结果与第一轮对照，7 张图板、12 个 SVG 和转台字节一致。OCCT 的时间戳和着色记录顺序使 STEP 与 layers.json 指纹变化。规范化时间后，着色段之前的 2,087,271 字节一致。交付保留 09f3974 的 STEP 与索引，重新验证并登记指纹。
3. validation.json 新增面积中心和铭牌间距，回读基准改为落盘 SVG。最大坐标差由内存曲线基准的 0.00004897 mm 更新为 0.00004828 mm。4,732 条边全匹配，31 个本地网页引用正常，9 张透明度贴图逐像素一致。浏览器回归使用 Chromium 158.0.8127.18 离线 WebGL 2。
4. 以 8b404b7 为基准，R2、C14、R2.2、Sol 库、硬件 JSON 和参考源均无更改。仓库检查 0 错误 0 警告，7 项单测通过。上轮的机械审计、实测缺口及维修例外继续有效。G2、G2b、G3、G6 保持开放，不含加工文件。
