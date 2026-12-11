# 跨模型委派运行日志（强制）

## 规则

1. **名称 ≠ 模型**。项目中的 `Sol` / `Astra` 特指 Codex 环境中的 `gpt-6.2-sol` / `gpt-6.2-astra`；DSH 子代理名称不是模型，禁止用重命名 DeepSeek 子代理来模拟。
2. 每次派发前必须核验：调用渠道、实际模型 ID、推理档位、认证状态、工作目录、分支、HEAD、工作区干净。
3. 运行必须保留日志：
   - 原始事件日志：`docs/runs/raw/<run-id>.jsonl`（或先存外部再归档）
   - 运行清单：`docs/runs/<run-id>.md`
   - 清单至少含：角色、渠道、模型 ID、推理档位、命令、认证方式、worktree/branch、HEAD、开始/结束时间、session/thread id、日志路径、退出码。
4. 运行开始后先检查日志中的 `turn_context` / `session_configured` 等事件，确认实际模型 ID；不一致立即停止，不得继续。
5. 代码交付必须来自该次运行的分支 commit；lead 复核后才合并。日志与结果一并提交。

## 模板

```markdown
# <role> run: <run-id>

- 角色：Sol / Astra
- 渠道：Codex CLI
- 模型：gpt-6.2-sol / gpt-6.2-astra
- 推理档位：high / xhigh
- 命令：`codex exec ...`
- 认证：`codex login status` = ...
- worktree/branch：...
- 基线 HEAD：...
- 开始/结束：...
- session/thread id：...
- 原始日志：docs/runs/raw/...
- 退出码：...
- 结论：...
```
