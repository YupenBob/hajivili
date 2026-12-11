# Codex Astra R1 运行清单（用量上限中断）

| 字段 | 记录 |
|---|---|
| 角色 | Astra（Codex GPT-6.2-Astra） |
| 渠道 / 模型 / 档位 | Codex CLI / `gpt-6.2-astra` / `xhigh` / provider OpenAI |
| 认证 | `codex login status` = `Logged in using ChatGPT` |
| 工作目录 / 分支 | `/home/ubuntu/hajivili-codex-astra` / `astra/codex-r1` |
| 开工基线 | `aa54b9b`（G1 已过；G2 未完成，D36 可逆概念） |
| xhigh session | `01a265eb-a92d-7be3-b607-13c8631d1c37` |
| 开始 / 中断 | 2026-12-11 16:24:32 UTC / 2026-12-11 16:31:49 UTC |
| 退出码 | `1` |
| 失败原因 | **Codex 用量上限**：`You’ve hit your usage limit ... try again at 8:58 PM`；不是模型/权限/任务错误 |
| 模型证据 | `docs/runs/raw/codex-astra-r1-xhigh.model.json` |
| 原始日志 | `docs/runs/raw/codex-astra-r1-xhigh.jsonl`（96 行，无账号字段）；high 试跑日志 `codex-astra-r1-high.jsonl` 保留为被替代记录 |
| 部分产物 | `hardware/assembly/round1/layout.py`（A/B/C/D 四套布置变量）、`check.py`（间隙核算草稿）；WIP commit `6eba8c6` |
| 完成度 | 未生成 `docs/astra-round1.md`，未 commit 完整交付；不能作为 G3 依据 |
| 恢复方式 | 8:58 PM 重置后，优先 `codex exec resume 01a265eb-a92d-7be3-b607-13c8631d1c37` 续跑；若 session 不可恢复，用同一 worktree/branch 以 `gpt-6.2-astra` / `xhigh` 重开，保留 WIP |
| 禁止 | 不得用 DSH 子代理替代 Astra；不得把 WIP 当最终布局；不得在 G2 前冻结尺寸 |

## 已确认的模型身份

`turn_context` / session rollout 记录 `gpt-6.2-astra`、`xhigh`、provider `openai`，session 与上述一致。high 试跑是用户要求切 xhigh 前主动停止的，未产生仓库文件；其日志保留。
