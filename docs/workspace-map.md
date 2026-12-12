# 工作区索引

> 2026-12-12 整理。旧 worktree 已移除，**分支和历史提交全部保留**；不删除运行日志、R2.2.2 回退或 R3 活动目录。

## 当前活动

| 路径 | 分支 | 用途 |
|---|---|---|
| `/home/ubuntu/hajivili` | `main` | 唯一主干；文档、R2.2.2 基线、品牌资源、制造规范 |
| `/home/ubuntu/hajivili-astra-r3` | `astra/r3` | **R3 活动 worktree**；Codex `gpt-6.3-astra` / xhigh；未合并 |
| `/home/ubuntu/hajivili-sol` | `sol/models-r1` | 旧 Sol 工具链 worktree（含 `.venv`）；分支已合并，保留作兼容环境 |
| `/home/ubuntu/hajivili-runs` | — | Codex 原始日志、模型证据、会话 rollout；不纳入 Git |

## 已移除工作目录（分支保留）

以下 worktree 已合并 main、工作区干净，已用 `git worktree remove` 清理；对应分支/远端提交仍可检出：

- `/home/ubuntu/hajivili-astra` → `astra/r1`（R1 研究）
- `/home/ubuntu/hajivili-astra-r2` → `astra/r2`（V 四案）
- `/home/ubuntu/hajivili-astra-r2.1` → `astra/r2.2.2`（R2.2.2 历史工作树）
- `/home/ubuntu/hajivili-codex-astra` → `astra/codex-r1`
- `/home/ubuntu/hajivili-codex-sol` → `sol/codex-r1`
- `/home/ubuntu/hajivili-sol-report` → `sol/report-xhigh`

分支仍在本仓库：`astra/*`、`sol/*`、`main`。需要复盘时：

```bash
git worktree add /home/ubuntu/review-<name> <branch>
```

## 归档位置

| 内容 | 位置 |
|---|---|
| R2.2.2 设计/品牌/宣传图 | `docs/astra-round2.2.2.md`、`hardware/assembly/round2.2.2/` |
| 宣传图 | `hardware/assembly/round2.2.2/press/` + `manifest.json` |
| 品牌权威源/规范 | `docs/brand/` |
| R3 任务书/执行单/切雕规范 | `docs/astra-r3-brief.md`、`docs/handoffs/astra-r3.md`、`docs/r3-layer-spec.md` |
| R3 活动产物 | `hardware/assembly/round3/`（未验收） |
| 运行证据 | `docs/runs/`；原始日志在 `/home/ubuntu/hajivili-runs/` |
| 历史三叶草 | `docs/references/r2/clover-logo.svg`（仅历史） |

## 清理规则

- 只有 **分支已合并、worktree 干净、无活动进程** 的目录才移除；分支与提交不删。
- R3 活动目录、R2.2.2 回退、日志、品牌源、`.venv` 不清理。
- 不把购物/聊天截图或个人信息放入仓库。
- 所有设计文件在教师审核前继续 `NOT FOR FABRICATION`。
