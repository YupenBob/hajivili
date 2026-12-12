# T54 · Astra R2.2.1 运行清单（用量上限中断，WIP）

**NOT FOR FABRICATION · 未完成 · 保留 WIP**

| 字段 | 记录 |
|---|---|
| 任务 | R2.2.1 C 方案定稿 + 品牌减重；任务书 `docs/astra-r2.2.1-brief.md` |
| 渠道 / 模型 / 档位 | Codex CLI 0.177.3 / `gpt-6.3-astra` / `xhigh` / provider `openai` |
| session | `01a26861-a637-7242-907d-83f1296454a2`（原 R2.2 6.3 会话，续跑） |
| worktree / 分支 | `/home/ubuntu/hajivili-astra-r2.1` / `astra/r2.2.1` |
| 起始 HEAD | `48fcd6d`（main；R2.2 已合并） |
| 中断 | 2026-12-12 06:50 UTC 左右触及 Codex 用量上限；提示 **9:00 AM 重置** |
| 退出码 | 1（外层 CLI）；无最终设计交付 |
| WIP | `hardware/assembly/round2.2.1/{lineage.py,emblem.py,results/structure.json}`；structure 回读 R2.2 STEP 481 实体，确认几何未变 |
| 原始日志 / 模型证据 | `docs/runs/raw/codex-astra-r2.2.1-63-xhigh.jsonl` / `.model.json` |
| 恢复 | 09:00 UTC 后 `codex exec resume 01a26861-a637-7242-907d-83f1296454a2 -m gpt-6.3-astra -c model_reasoning_effort=xhigh`；从 WIP commit 继续 |
| 边界 | 不得把 WIP 当最终；不得用 DSH 替代；C14/R2.2 保留；NOT FOR FABRICATION |
