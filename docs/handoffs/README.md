# 移交队列

> 本目录存放可直接转交给各智能体的完整任务提示词。提示词自带工程背景、输入、约束、产物与验收标准，接收方不需要回看聊天记录。
> 状态以 `docs/task-board.md` 为准；每次移交后，lead 在台账中更新状态与 commit。

## 当前队列

| 轮次 | 接收方 | 文件 | 触发条件 | 状态 |
|---|---|---|---|---|
| R1 | Sol | `sol-r1.md` | 立即 | 可转交 |
| R1 | Codex | `codex-r1.md` | 立即（Codex 额度有限，建议先批准再派发） | 可转交 |
| R1 | Astra | `astra-r1.md` | G1 模型库验收 + G2 关键尺寸实测通过 | 暂缓 |
| — | York/ZTY | `../measurement-plan.md` | 硬件到货 | 等待 |
| — | STEM 老师 | `../measurement-plan.md` 第 9、11 节 | 硬件到货 | 等待 |

## 转交规则

1. 转交时连同仓库地址与当前 commit 一起给出；接收方先 `git pull` 再开工。
2. 接收方不得修改 `docs/requirements.md` 的冻结需求；发现冲突先报告。
3. 交付必须提交到仓库，并回报 commit、文件、命令、测试结果、限制。
4. lead 验收后才更新任务状态；口头"已完成"不算。
5. 未通过 G6 前，任何加工文件保持 `NOT FOR FABRICATION`。
