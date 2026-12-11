# Codex Astra R1 运行清单 · 同一线程恢复交付

**NOT FOR FABRICATION**。T30 工程产物已在 `astra/codex-r1` 提交。四套方案中 B、A 入围，首选 B、后备 A，G2/G3 待复核与选案。[第一轮报告](../astra-round1.md)｜[逐对初检](../../hardware/assembly/round1/collision-check.md)

## 本次恢复

| 字段 | 实际记录 |
|---|---|
| 角色、渠道、版本 | Astra；Codex CLI `exec resume` 0.169.0，session originator 为 `codex_exec`，provider 为 `openai` |
| 模型、档位、权限 | 恢复轮次的 `turn_context` 为 `gpt-6.2-astra` / `xhigh` / `danger-full-access`，审批策略 `never`。原执行单写 high，本轮沿用 WIP 清单记录的用户切换决定和指定线程。 |
| 认证与型号核验 | `codex login status` 输出 `Logged in using ChatGPT`，退出 0；`codex debug models` 返回目标 slug，含 high 和 xhigh。实际使用的档位由本轮事件确认。 |
| 工作目录 / 分支 | `/home/ubuntu/hajivili-codex-astra` / `astra/codex-r1` |
| 开工状态与同步 | `git rev-parse HEAD` 为 `9dcbe447ecabef1e7ba960627ff891326f1df5a3`；`git status --short` 为空；`git pull --ff-only origin astra/codex-r1` 返回 Already up to date。承接 `6eba8c6` 布置/检查器及 `9dcbe44` 中断清单。 |
| 时间（UTC） | 恢复轮次配置 2026-12-11 20:59:44.355；工程提交完成 2026-12-11 21:11:14。时间终点取实际 Git 提交。 |
| session / thread | `01a265eb-a92d-7be3-b607-13c8631d1c37`，沿用中断前线程 |
| 产物 commit | `e73cf37b5d67b4057d5fdae5523324e81c4e11be`，包含报告、D40、间隙脚本增量、复算与碰撞说明。 |
| 退出码 | 工程验收与 Git 提交命令为 **0**，见快照末条 `item.completed`；间隙复算、敏感性取样、材料预算、仓库检查及 7 项单元测试均为 **0**。中断前外层 CLI 为 **1**。本次外层 CLI 退出码 **0**（lead 启动器记录；恢复轮次于 2026-12-11 21:13 UTC 结束）。 |
| 原始 CLI 事件 | lead 启动器输出到 `/home/ubuntu/hajivili-runs/raw/codex-astra-r1-resume.jsonl`；仓内保存从恢复开始到工程提交成功的连续原始前缀，共 104 个事件、208,493 字节。 |
| 快照校验 | SHA-256 `2445c995bb366b47fa776340679eacd352646624dd5cf9b76e5d68ee809cd325`。配置摘录含对应 rollout 路径，仅保留身份核验字段。 |
| 工程日志 | `/home/ubuntu/hajivili-runs/validation/astra-r1-resume/`，含 `nominal.tsv`（含全部实例对和坐标，SHA-256 `14bec985328352e1c1527cb039bf50a0a23f7273ee54e47ed754addb7ec47d91`）、`sensitivity.log`、`material.log`、`repo.log`、`unit.log`。 |

[恢复轮次模型证据](raw/codex-astra-r1-resume.model.json)｜[原始 CLI 事件工程快照](raw/codex-astra-r1-resume.engineering.jsonl)

实际启动命令（换行仅排版）。标准输出和标准错误由启动器合并存入上表原始 CLI 日志。

```bash
cd /home/ubuntu/hajivili-codex-astra
codex exec resume 01a265eb-a92d-7be3-b607-13c8631d1c37 \
  -m gpt-6.2-astra -c model_reasoning_effort=xhigh \
  --dangerously-bypass-approvals-and-sandbox --dangerously-bypass-hook-trust \
  --json -o /home/ubuntu/hajivili-runs/codex-astra-final-resume.txt \
  'Codex usage limit should be reset. Continue Astra R1 from WIP commits 6eba8c6/9dcbe44 in this worktree. Read docs/handoffs/codex-astra-r1.md and docs/handoffs/astra-r1.md. Complete the multi-category + redundant concept study: >=8 dimensions, >=4 coherent combinations, 2 finalists, Plan A/B/C for each critical conflict with G2 trigger thresholds, primary+fallback. Keep it reversible, no DXF, no freeze. Commit on astra/codex-r1 only; write the run manifest and round-1 report. Do not use DSH.' \
  > /home/ubuntu/hajivili-runs/raw/codex-astra-r1-resume.jsonl 2>&1
```

## 检验与处置

```bash
/tmp/hajivili-codex-r1-venv/bin/python hardware/assembly/round1/check.py --pairs --bounds
/tmp/hajivili-codex-r1-venv/bin/python hardware/assembly/round1/check.py --aa-offset 1 0
/tmp/hajivili-codex-r1-venv/bin/python hardware/assembly/round1/check.py --without-holder
python3 hardware/assembly/round1/compare.py
python3 tools/check_repo.py
python3 -m unittest discover -s tests
git diff --cached --check
```

- G1 输入完整，10 条模型记录、72 条假设，当前实测记录为零。只在本分支提交。项目台账由 lead 维护。
- 9 个形态维度、4 套连贯组合、2 套 finalist、10 项 Plan A/B/C。每套 120 对运行间隙，A/B/C/D 最小 g 依次为 2.00、2.10、−12.00、−6.50 mm；前两套入围。验证四案 11 个工况共 44 个表格极值，仓库检查零错误、零警告，7 项测试通过。
- 对每套取 7 个 AA 偏置点及 1 个无盒情景。以屏边与内向键线为例，A 横向偏置 1 mm 后 g 降至 1.03；B 左键组的板长加插头占用上限为 34。原孔、支承、真实线束、握感和重心待实物与老师审核。所有尺寸可逆。

## 历史运行与 WIP

| 轮次 | 状态与证据 |
|---|---|
| 16:22 high 试跑 | 上次清单记录在用户切换档位时停止，[原始事件](raw/codex-astra-r1-high.jsonl)及[模型摘录](raw/codex-astra-r1-high.model.json)保留。 |
| 16:24:32–16:31:49 xhigh | 同一正式线程从干净 `aa54b9b` 开工，曾因 Codex 用量上限中断，外层退出 1。[原始事件](raw/codex-astra-r1-xhigh.jsonl)及[模型摘录](raw/codex-astra-r1-xhigh.model.json)保留。 |
| 16:25:38 的工程子运行 | 中断前 xhigh 线程曾按原执行单启动 Codex CLI `gpt-6.2-astra / high`，经 `turn_context` 核验，为 WIP 提供布局/检查草稿。thread 为 `01a265ec-a870-71a3-ac1d-df6e6e7c93e9`，基线 `aa54b9b`，目录和分支同上。启动命令见上一行 xhigh 原始事件。独立原始日志为 `/home/ubuntu/hajivili-runs/astra-r1-high-uPI25x5i/events.jsonl`，SHA-256 `42733992c735a4d9bfcc6051c0e3560c79f5567d2b75ec94c929328c8bf9e553`，模型摘录同目录 `model-evidence.json`。最后事件约 16:31:47 UTC，未取得该子进程退出码。 |
| WIP 与本轮分界 | lead 将未完成产物留在 `6eba8c6`、将中断日志留在 `9dcbe44`。20:59 恢复后，本轮 xhigh 线程直接复算、扩展检查器、完成报告及工程提交。 |
