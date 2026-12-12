# Astra R2 执行单（Codex `gpt-6.2-astra` / xhigh）

> 本文件只给 **Codex CLI** 执行；不得转给 DSH 子代理。

- 角色：Astra（Codex GPT-6.2-Astra）
- 渠道：Codex CLI（`codex exec`）
- 模型：`gpt-6.3-astra`（D44；R2 专用，原 6.2 会话保留不混用）
- 推理档位：`xhigh`（用户说明 6.3 可用额度约为 6.2 的 2–3 倍）
- 权限：full access
- 工作方式：独立 worktree/branch，由 lead 指定；不 push main
- 任务书：`docs/astra-r2-brief.md`（完整需求，优先）
- 输入：`AGENTS.md`、`docs/requirements.md`、`docs/requirements-r2.md`、`docs/design-decisions.md`（D41–D43）、`docs/task-board.md`、`hardware/components.json`、`bom.json`、`constraints.json`、`hardware/models/**`、`docs/astra-round1.md`、`hardware/assembly/round1/*`、`docs/references/r2/*`、`docs/sol-r1-acceptance.md`、`docs/runs/README.md`

## 目标

R1 的 A/B **不作为最终布局**；重新求解一台紧凑、复古像素游戏机形态的整机。外部操控布局优先，内部结构反向求解；至少三套候选、Pareto、推荐；有电池/无电池独立比较。

## 硬约束（不得违反）

1. 左摇杆左上、左下十字键；右上 ABXY 菱形；右下摇杆。**禁止** 2×2、交错、斜列、矩阵。
2. ABXY：上 X 黄、右 A 红、下 B 蓝、左 Y 绿；同组中心线对齐、同一几何中心、间距统一。
3. 4 英寸屏 AA 视觉居中；灯/蜂鸣器移至屏幕上方偏左/偏右，顶部功能带统一；蜂鸣器隐藏，正面只留声孔阵列。
4. 浅色木纹、局部超椭圆角、独立分层雕刻；产品名/Logo 预留。
5. 紧凑目标 220×120×40 mm 是挑战值，不是冻结；不得用删除功能/压线/虚构尺寸换紧凑。
6. 不得仅凭 AABB 重叠否决；关键冲突用真实 STEP 实体/布尔/装配关系复核。
7. 不修改现有电子模块本身；同组按键排针同向降为软约束，允许独立旋转/多高度/改托架/线束。
8. 电源、焊接、胶合、激光由创作者确认；V1 不设计机内充电。
9. 所有输出 `NOT FOR FABRICATION`；G2 未完成，不冻结外廓/开孔。
10. 只提交本分支，不 push main；日志/模型证据/运行清单按 `docs/runs/README.md`。

## 交付

- 至少 3 套符合十字/菱形操控的候选，含紧凑度/可靠性 Pareto 与明确推荐；
- 完整可编辑参数化整机 3D 模型（优先 CadQuery/Python 或可继续编辑的 CAD 源）、STEP；
- 正/背/侧/内部/爆炸视图；含全部元件、安装结构、线束包络的装配预览；
- 实体/包络碰撞检查（真实 STEP，不只 AABB）；
- 独立激光雕刻/像素装饰层（可编辑 SVG/DXF，标 NOT FOR FABRICATION，不含激光参数）；
- 有电池/无电池独立布局及定量比较；如无电池明显更优，可推荐为 V1.0 首选；
- 相对 R1 的长宽厚/体积/屏占比/操控/材料/重量对比；
- 失败方案、极限分析、G2 待测项、参数敏感性、后续修订；
- 运行清单、原始日志、模型/档位证据、commit。

## 执行要求

- 先核对 HEAD/工作区；读任务书与输入；建立外部布局硬约束，再做内部反向求解。
- 先用参数化脚本做尺寸链/候选搜索/碰撞，再做必要 CAD；不要只画外观图。
- 允许明确记录的临时参数，但必须可替换、可复算；不得把假设写成实测。
- 额度不足/被中断时保留 WIP、commit、日志和恢复命令；不得用 DSH 替代。
- 软预算约 120 分钟；走不通就记录并换方向，不卡死；一次交付完整报告。
