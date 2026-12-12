# T47 · Astra R2.2 运行清单

**NOT FOR FABRICATION · 2026-12-12 UTC · 交 T48 复核，未冻结**

| 核验项 | 本次记录 |
|---|---|
| 任务 | [执行单](../handoffs/astra-r2.2.md)、[任务书](../astra-r2.2-brief.md)、[R2.2-01…14](../requirements-r2.2.md)、D48。接续同一会话，无跨模型派发或替代代理 |
| 实际渠道 | Codex CLI 0.177.3，codex_exec，openai，exec resume。已核对 session_meta、turn_context、进程 argv 与 thread.started |
| 模型及推理 | `gpt-6.3-astra`，`xhigh` |
| 认证与权限 | `codex login status` 返回 Logged in using ChatGPT。danger-full-access，approval_policy never。未归档任何认证凭证 |
| 工作区 | `/home/ubuntu/hajivili-astra-r2.1`。沿用原目录。起始 `git status -sb` 仅有 `## astra/r2.2` |
| HEAD | `f33a2005fe0e012cf56b586f5db37564afa12695`。C14 STEP SHA-256 为 `c707d8fcd4dde8cef1a83553b443cac158d51da10545a7d75e30c516f5376003` |
| session / thread | `01a26861-a637-7242-907d-83f1296454a2` |
| R2.2 turn | `01a268b8-d50c-7b31-a812-9bf232be6b58` |
| 时间 | 原会话开始 03:52:39.749。续跑开始 05:27:53.404，工程交付 05:58:17。最终复核起止见 checks.log |
| 分支提交 | `62a434efec7b4acd4db7e07649c86406cb7085e9` 为几何与曲线检查点。完整工程交付 `ed6f30bee3776bca488a740e84f0c93c57637721`。清单及日志另在 astra/r2.2 提交。未合并、未推送 |
| 退出码 | 五个装配子任务、角区与柱形搜索、几何/曲线、渲染、转台、最终回读、离线浏览器和文件核验均为 0。仓库检查见 checks.log。外层 Codex CLI 退出码 **0**（lead 启动器记录；2026-12-12 05:58 UTC 结束） |

[模型、上下文和完整 argv](raw/codex-astra-r2.2-63-xhigh.model.json) · [原始 JSON 事件节选](raw/codex-astra-r2.2-63-xhigh.jsonl) · [工程命令输出](raw/codex-astra-r2.2-63-xhigh.engineering.log) · [归档检查](raw/codex-astra-r2.2-63-xhigh.checks.log) · [交付报告](../astra-round2.2.md) · [归档校验表](../../hardware/assembly/round2.2/results/archive.json)

原命令的最后一个参数全文见 cli_argv，命令形式如下。

```bash
codex exec resume 01a26861-a637-7242-907d-83f1296454a2 \
  -m gpt-6.3-astra -c model_reasoning_effort=xhigh \
  --dangerously-bypass-approvals-and-sandbox --dangerously-bypass-hook-trust --json \
  -o /home/ubuntu/hajivili-runs/codex-astra-r2.2-63-final.txt "$R22_PROMPT"
```

原始日志位于 `/home/ubuntu/hajivili-runs/raw/codex-astra-r2.2-63-xhigh.jsonl`。保留至工程提交的 item_116 完成事件，共 219 条 JSON 原行。去掉含无关进程信息及其检索摘要的 item_67、item_101 完成事件。两次预览在图片写完前读取的非 JSON 提示单列于 engineering.log 末尾，随后正常查看。开头两条 error 为启动端 hook 开关提示。

## 运行与恢复记录

在 [R2.2 目录](../../hardware/assembly/round2.2/README.md) 分阶段执行。早期环境探查无 Embree，使用本轮 C++ 渲染器。最初四档批处理外壳 item_10 记录 143，四份子进程及 grid 日志均记录 0，交付时又逐套独立回读。早期 H1 试柱被后续 10 × 8.75 方案取代，仅归档后者。初轮浏览器和回读检查 item_75、item_78 记录 143，当时图集尚未全部生成。复跑后 12 张图离线加载和六套 STEP 回读均通过。其他非零探查为尚未产生的临时文件或环境检查。工程日志中每案六个叹号为摇杆粗包络命中，后续 section_proof 及 refined 字段记录连续带复核。项目未删除这些命中。

```bash
cd hardware/assembly/round2.2
export PYTHON=/tmp/hajivili-codex-r1-venv/bin/python
export PYTHONPATH=/tmp/r22-deps:/tmp/r21-deps
export OPENBLAS_NUM_THREADS=1
for n in 20 24 28 32 grid H1 detail; do "$PYTHON" -u unit.py "$n"; done
"$PYTHON" section_check.py
"$PYTHON" graphics.py
"$PYTHON" curves.py
"$PYTHON" geometry.py
"$PYTHON" studio.py hero orthos structure
"$PYTHON" proofs.py
"$PYTHON" turntable.py
"$PYTHON" evidence.py
"$PYTHON" verify_archive.py --record
env -u PYTHONPATH CHROMIUM=/home/ubuntu/.cache/ms-playwright/chromium-1254/chrome-linux-arm64/chrome python3 check_browser.py
cd ../../..
python3 tools/check_repo.py
python3 -m unittest discover -s tests -v
```

首行循环按依赖串行列出等效重建步骤。本轮四档曾并发计算，最后的 `rebuild.sh` 汇总这些步骤并逐任务检查退出码。单独检查已提交文件用 `verify_archive.py`，无需 `--record`。
