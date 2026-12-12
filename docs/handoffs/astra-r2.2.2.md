# Astra R2.2.2 执行单（Codex `gpt-6.3-astra` / xhigh，接续原 R2.2.x 会话）

> 只给 Codex CLI 执行；禁止 DSH 替代。**接续原 R2.2.x 6.3 会话，不新开对话。**

- 角色：Astra（Codex GPT-6.3-Astra）
- 模型/档位：`gpt-6.3-astra` / `xhigh`
- 旧 session：`01a26861-a637-7242-907d-83f1296454a2`（R2.1/R2.2/R2.2.1 同一 6.3 会话）
- 工作目录：`/home/ubuntu/hajivili-astra-r2.1`（保留路径续会话）
- 分支：`astra/r2.2.2`（从 main 切换；R2.2.1 分支/提交保留）
- 基线：R2.2.1 C，`hardware/assembly/round2.2.1/results/front-C.svg`、`docs/astra-round2.2.1.md`
- 任务书：`docs/astra-r2.2.2-brief.md`
- 参考：`docs/references/r2/E-emblem-ref.webp`

## 唯一改动

- 正面顶带三叶草替换为 **E 型「星核 H」**，实际宽度 **11.5 mm**，保持原始比例。
- 路径（evenodd）：
  `M-15 -12H-9V-5H-5L0 -10L5 -5H9V-12H15V12H9V5H5L0 10L-5 5H-9V12H-15Z M0 -4L4 0L0 4L-4 0Z`
- 深棕色雕刻；中央菱形镂空保留木材本色。
- 细调两侧横线长度/间距/平衡；其余顶带元素不动。

## 保持不变

- 背面保留 R2.2.1 小型描边三叶草、品牌文字、铭牌和构图。
- C 短弧/方向尖点/中心标记/屏侧星芒/连续边框/像素场景全部保留。
- 机身尺寸、28 mm 角区、超椭圆、内部装配、硬件、无电池供电、机械 STEP 不变。
- 不重做机械布局；无无关修改。

## 交付

- 正面/背面渲染（真实几何/矢量层）。
- 更新后的正面 SVG、独立 CAD 雕刻层、图层/结构复核。
- 最小雕刻细节检查（中央菱形、最小线宽/间距、实际尺度清晰度）。
- R2.2.1 vs R2.2.2 对照；整机协调复核；报告/运行清单/模型证据/commit。
- 保留 R2.2.1 完整回退；NOT FOR FABRICATION；不冻结、无加工文件。
- 只提交 `astra/r2.2.2`，不 push main；额度不足保留 WIP；禁止 DSH。
