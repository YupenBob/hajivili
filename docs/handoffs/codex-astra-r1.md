# Codex Astra R1 执行单（`gpt-6.2-astra`，high）

> 本文件只给 **Codex CLI** 执行，不得转给 DSH 子代理。

- 角色：Astra（Codex GPT-6.2-Astra）
- 渠道：Codex CLI（`codex exec`）
- 模型：`gpt-6.2-astra`
- 推理档位：`high`
- 权限：full access
- worktree/branch：`/home/ubuntu/hajivili-codex-astra` / `astra/codex-r1`
- 基线：main `32c816b`（或 lead 指定更新 HEAD）
- 任务书：`docs/handoffs/astra-r1.md`（多分类 + 冗余）
- 输入：`hardware/models/manifest.json`、`validation.md`、`assumptions.json`、`docs/sol-r1-acceptance.md`
- 运行协议：`docs/runs/README.md`

## 执行要求

1. 先 `git rev-parse HEAD`、`git status --short`，记录 HEAD；确认 G1 已过、G2 未完成。
2. 按 `astra-r1.md` 做**多分类 + 冗余**概念布局，不是两套方案：
   - 至少 8 个分类维度、形态学矩阵；
   - 至少 4 套连贯组合，其中 2 套 finalist；
   - 每个关键冲突至少 Plan A/B/C 两备选，写 G2 触发阈值与切换代价；
   - primary + fallback，给翻转条件。
3. 不冻结外廓/开孔/结构/板厚；不出 DXF/加工图；不命名产品；不设计电源/充电。
4. 直接消费 Sol 模型/包络；不重复建模；发现明确缺陷才记录修正。
5. 交付 `docs/astra-round1.md`；可选 `hardware/assembly/round1/` 轻量概念文件。
6. 只在本分支 commit；不 push main。
7. 写 `docs/runs/2026-12-11-codex-astra.md`：命令、模型、档位、HEAD、开始/结束、产物 commit、关键数字、限制。原始日志由 lead 保存并关联。
8. 报告中明确哪些是假设、哪些必须 G2 实测；不得声称 G2/G3 已通过。
