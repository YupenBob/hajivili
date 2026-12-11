# Sol R1 预览图（非测量资料）

旧版三张 PNG 由 lead 从 `sol/models-r1` 分支（最终 commit `2878fe2`）的 STL 临时渲染，用于快速查看 M01/M02/M01+M02 的体块关系。

- **不是实测、不是三视图、不能用于量取尺寸**；色块是 schematic 着色，连接器/针座按保守包络显示。
- M01 预览板面上的深色三角是 matplotlib 对共面实体的着色/深度伪影；STEP 的 8 个 Body 实体已通过 `isValid` 与 bbox 回读。
- 正式几何以 `hardware/models/step/*.step` 与 `manifest.json` 为准；所有模型仍为 `provisional / NOT FOR FABRICATION`。

## Codex Sol R1 新版总览

![Codex Sol R1 元器件模型总览](hajivili_codex_sol_r1.svg)

`hajivili_codex_sol_r1.svg` 是对聊天中 PNG 总览的同源 SVG 重渲染，直接读取 `aa54b9b64ad214e43bc2cb6e9723cef686152245` 的十个 STL，采用相同等轴视角和卡片顺序。颜色为示意、各件独立缩放，不是测量或制造图。旧版三张 PNG 仅保留为历史预览。
