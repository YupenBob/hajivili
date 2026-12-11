# Codex Sol R1 执行单（`gpt-6.2-sol`，high）

> 本文件只给 **Codex CLI** 执行，不得转给 DSH 子代理。

- 角色：Sol（Codex GPT-6.2-Sol）
- 渠道：Codex CLI（`codex exec`）
- 模型：`gpt-6.2-sol`
- 推理档位：`high`
- 权限：full access
- worktree/branch：`/home/ubuntu/hajivili-codex-sol` / `sol/codex-r1`
- 基线：main `5949bba`（或 lead 指定的更新 HEAD）
- 任务书：`docs/handoffs/sol-r1.md`（完整工程要求）
- 运行协议：`docs/runs/README.md`

## 执行要求

1. 先 `git rev-parse HEAD`、`git status --short`，确认工作区干净；记录 HEAD。
2. `hardware/models/` 已有一版 **DSH 代跑的 preliminary 库**。本轮是**独立审查 + 必要修订**，不是无条件推倒：
   - 逐类复核尺寸来源、几何有效性、body/material 分离、六类包络、manifest/assumptions、测试；
   - 能保留的保留；只有证据表明错误/不可追溯/违反契约时才重建该部分，并记录理由；
   - 不删除仍有效的模型来“重置”。
3. 不修改 `components.json` / `bom.json` / `gpio-map.json` / 冻结需求；不命名产品；不输出整机布局/DXF。
4. 复跑并补充测试；交付 `hardware/models/validation.md`、`manifest.json`、`assumptions.json`。
5. 在本分支 commit；不 push main。
6. 写 `docs/runs/2026-12-11-codex-sol.md` 运行清单：命令、模型、推理档位、HEAD、开始/结束、产物 commit、测试结果、限制。原始日志由 lead 保存并在验收时关联。
7. 报告中明确哪些是审查接受、哪些是修订、哪些是重建；不得声称 G1 已通过（lead 验收后才关闭）。
