# Astra R2.1 执行单（Codex `gpt-6.3-astra` / xhigh）

> 只给 Codex CLI 执行；禁止转给 DSH 子代理。

- 角色：Astra（Codex GPT-6.3-Astra）
- 渠道：Codex CLI（`codex exec`）
- 模型：`gpt-6.3-astra`
- 推理档位：`xhigh`
- 权限：full access
- 工作方式：独立 worktree/branch；不 push main
- 任务书：`docs/astra-r2.1-brief.md`（优先）
- 基线：R2 V，`hardware/assembly/round2/results/V.step`、`docs/astra-round2.md`
- 参考：`docs/references/r2/layout-ref-01.png`、`layout-ref-02.png`
- 输入：`AGENTS.md`、`docs/requirements-r2.1.md`、`docs/design-decisions.md` D45/D46、`hardware/models/**`、`hardware/assembly/round2/**`、`docs/runs/README.md`

## 目标

保留 R2 V 的无电池外接供电路线、硬件功能、内部架构和复古木质方向；精修工业设计，解决摇杆开孔外露、八键过松，并同步压缩整机长宽厚/提高屏占比。**不推倒重来。**

## 硬约束

1. 标准十字（左下）与 ABXY 菱形（右上）不变；颜色/方位不变；不得 2×2/交错/斜列。
2. 雕刻至少 3 套可切换方案，独立可编辑矢量层；产品名/Logo 留白。
3. 摇杆不得为缩小开孔限制行程；必须分析面板高度处的连续截面；未知参数做敏感性。
4. 八键目标四向半径 12–15 mm；允许任意合理 PCB 旋转/多高度/新托架/线束；真实 STEP 布尔，不得仅 AABB；达不到给计算出的最小可行半径、冲突实体和代价，不得称现有离散搜索为极限。
5. 保留 V 作为回退基线；交付前后装配/正/内/侧/爆炸对比；同步尝试减小长宽厚、提高屏占比，不得只移按钮不改壳。
6. 不改现有电子模块；不设计机内充电；电源/焊接/胶合/激光创作者确认。
7. 全部 NOT FOR FABRICATION；不冻结尺寸、不出加工文件。
8. 只提交本分支，不 push main；保留模型/档位/日志/session/Git 证据。

## 交付

- `docs/astra-round2.1.md`：设计变更、三套雕刻、摇杆开孔/遮蔽截面、八键搜索/最小半径/冲突/代价、整机优化、前后对比、敏感性/G2。
- `hardware/assembly/round2.1/`：参数化源、至少 1 份推荐 STEP、正/背/内/侧/爆炸视图、碰撞/布尔记录、雕刻 SVG 分层。
- 三套可切换雕刻 SVG（独立图层，NOT FOR FABRICATION）。
- 对比 R2 V 的长宽厚/体积/屏占比/键心距/摇杆缝隙；失败方案与极限分析。
- 运行清单、原始日志、模型证据、commit。

## 执行

- 先核对 HEAD/工作区；读任务书、R2 V 报告/STEP、参考图；建立前后基线。
- 先做真实 STEP/布尔和参数搜索，再做外观细化；不要只画效果图。
- 软预算约 120 分钟；额度不足/中断保留 WIP、commit、日志、恢复命令；不得用 DSH 替代。
- 一次交付完整报告；走不通记录并换方向，不卡死。
