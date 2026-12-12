# T44 · Astra R2.1 运行清单

**NOT FOR FABRICATION · 2026-12-12 UTC · T45 待审，G2/G3 未关闭**

| 核验项 | 结果 |
|---|---|
| 任务 | [执行单](../handoffs/astra-r2.1.md)、[任务书](../astra-r2.1-brief.md)、D46、R2.1-06，针对 V 的新会话，未转交或启用替代代理 |
| 渠道与身份 | Codex CLI 0.177.3，codex_exec，openai。实际 turn_context 与启动参数一致，为 `gpt-6.3-astra` / `xhigh` |
| 认证、权限 | `codex login status` 返回 Logged in using ChatGPT。danger-full-access，approval_policy never。仅留认证状态 |
| 工作目录和分支 | `/home/ubuntu/hajivili-astra-r2.1` · `astra/r2.1`。起始 `git status -sb` 仅有 `## astra/r2.1` |
| 基线 | `7d417c91cee3e855f4855b2cf6882685943a7d53`。R2 V 的 SHA-256 为 `cf8248e99c031a52f747154c87f5189224122a43dfbacdc238fcacb656fac10a` |
| session / thread | `01a26861-a637-7242-907d-83f1296454a2` |
| turn | `01a26861-a7a2-7190-964c-2973df9421c6` |
| 起止 | 会话始于 03:52:39.749。四案整批重建 04:07:36 至 04:11:07。补充临界点整机检查、回读和报告后，工程交付于 04:16:38 完成。归档检查时间见日志 |
| 分支提交 | `0413a83e3b7ee90cad8b7796d287eebc798f8844` 为中间检查点。完整交付为 `f7a4b40b18b776c7e86bbd4f03225715a6fa6582`。清单及证据另随本分支提交。未合并、未推送 |
| 已观察的退出码 | 四份装配、搜索、截面、视图、整批 rebuild、补充 boundary、最终 verify、浏览器交互检查均为 0。仓库检查见下方 checks.log。外层 Codex CLI 退出码 **0**（lead 启动器记录；2026-12-12 04:18 UTC 结束） |

[真实启动身份与 argv](raw/codex-astra-r2.1-63-xhigh.model.json) · [CLI 原始事件节选](raw/codex-astra-r2.1-63-xhigh.jsonl) · [工程输出](raw/codex-astra-r2.1-63-xhigh.engineering.log) · [仓库与归档检查](raw/codex-astra-r2.1-63-xhigh.checks.log) · [交付报告](../astra-round2.1.md)

启动命令如下，最后的提示词全文见身份记录 cli_argv。

```bash
codex exec -m gpt-6.3-astra -c model_reasoning_effort=xhigh -s danger-full-access \
  --dangerously-bypass-approvals-and-sandbox --dangerously-bypass-hook-trust \
  -C /home/ubuntu/hajivili-astra-r2.1 --json \
  -o /home/ubuntu/hajivili-runs/codex-astra-r2.1-63-final.txt "$R21_PROMPT"
```

CLI 事件源为 `/home/ubuntu/hajivili-runs/raw/codex-astra-r2.1-63-xhigh.jsonl`。入库的是截至工程提交后的 177 条原始 JSON 事件，按字节保留行。省略开头的非 JSON 提示和 item_5 的完成事件，后者混有无关会话的路径和编号。本轮身份由 [会话身份记录](raw/codex-astra-r2.1-63-xhigh.model.json) 中的 session_meta、turn_context、实际 argv 和 thread.started 交叉核对。原始会话路径见 session_rollout。最初两条 error 为启动端 hook 开关提示。早期环境探查缺 SciPy，已装入临时目录。早期试跑遇到临时目录的同名模块，改在本轮目录执行。补充临界检查时发现与 R2 的 review 模块重名，已将本轮图册入口命名为 gallery.py，再单独复跑。

工程日志按四案重建、补充临界点、最终回读和浏览器测试排序。重建阶段各案打印的六个 `!` 是完整 Sol 粗圆柱命中，JSON 中逐条关联连续轴向带证据。装配统计见 [各案索引](../../hardware/assembly/round2.1/results/comparison.json)。原整批命令之后加入的临界点步骤已纳入最终 rebuild.sh。归档数据未包含临时依赖或加工文件。

```bash
cd hardware/assembly/round2.1
export PYTHON=/tmp/hajivili-codex-r1-venv/bin/python
export PYTHONPATH=/tmp/r21-deps
bash rebuild.sh
"$PYTHON" boundary.py
"$PYTHON" gallery.py
"$PYTHON" verify.py
env -u PYTHONPATH python3 browser_check.py
cd ../../..
python3 tools/check_repo.py
python3 -m unittest discover -s tests
```

[环境与独立复算](../../hardware/assembly/round2.1/README.md)。本轮保持 V、Sol、R1 和硬件参数库原样。名义检查不能替代无电全行程、线束、手感、强度、装配和教师审核。
