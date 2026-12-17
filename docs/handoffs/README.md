# 移交队列

> 本目录存放可直接转交给各智能体的完整任务提示词。提示词自带工程背景、输入、约束、产物与验收标准，接收方不需要回看聊天记录。
> 状态以 `docs/task-board.md` 为准；每次移交后，lead 在台账中更新状态与 commit。

## 当前队列

| 轮次 | 接收方 | 文件 | 触发条件 | 状态 |
|---|---|---|---|---|
| R1 | Codex Sol `gpt-6.2-sol` | `sol-r1.md` | — | 已完成；G1 通过（`25d59b0`） |
| R1 | Codex | `codex-r1.md` | 用户批准额度后 | 可转交（待批准） |
| R1 | Codex Astra `gpt-6.2-astra` | `astra-r1.md` | G1 已过；G2 前按 D36 可逆概念 | 已完成但不作最终：A/B 均否决 |
| R2 | Codex Astra `gpt-6.3-astra` | `astra-r2.md` | 用户 R2 任务书 + D44；xhigh | 已完成；V 推荐 |
| R2.1 | Codex Astra `gpt-6.3-astra` | `astra-r2.1.md` | R2 V 基线；D46；xhigh | 已完成；C14 推荐 |
| R2.2 | Codex Astra `gpt-6.3-astra` | `astra-r2.2.md` | C14 基线；D48；旧 6.3 会话 | 已完成；B/28/3.5 |
| R2.2.1 | Codex Astra `gpt-6.3-astra` | `astra-r2.2.1.md` | R2.2 基线；C 正式；D50 | 已完成/验收 |
| R2.2.2 | Codex Astra `gpt-6.3-astra` | `astra-r2.2.2.md` | R2.2.1 C；E 型徽记；D52 | 进行中 |
| — | York/Jutzly | `../measurement-plan.md` | 硬件到货 | 等待 |
| — | STEM 创作者 | `../measurement-plan.md` 第 9、11 节 | 硬件到货 | 等待 |

## 转交前检查（每轮）

- [ ] `git pull`，运行 `git rev-parse HEAD` 并把 hash 写进转交消息；工作区干净，无并发编辑。
- [ ] **额度**：Codex 轮次已获用户批准；Sol/Astra 不受 Codex 额度约束。Astra 的 G1/G2 门槛是技术原因，不是额度。
- [ ] **创作者审批点**：G2b 试切、G4 电气（供电/电平/上拉/电流/电池）、G6 加工；未签字前不得通电/焊接/激光加工。
- [ ] **写权限**：main 还是分支/PR；无直连通道时由谁转交、谁更新台账。
- [ ] **G1/G2 证据**：manifest + validation + assumptions、measurement-plan 回填、O14/O05/O06 等影响布局项已关闭或列入敏感性；不能只看文件存在。
- [ ] **基线冻结**：转交期间不改 `components.json`/`gpio-map.json`/测量值；发现冲突先回报。

## 转交规则

1. 转交时给出仓库地址与 `git rev-parse HEAD`；接收方先 `git pull` 再开工，不使用旧 hash。
2. 接收方不得修改 `docs/requirements.md` 的冻结需求；发现冲突先报告。
3. 交付必须提交到仓库，并回报 commit、文件、命令、测试结果、限制。
4. lead 验收后才更新任务状态；口头"已完成"不算。
5. 未通过 G6 前，任何加工文件保持 `NOT FOR FABRICATION`。
