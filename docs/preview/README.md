# Sol R1 预览图（非测量资料）

本目录三张 PNG 由 lead 从 `sol/models-r1` 分支（最终 commit `2878fe2`）的 STL 临时渲染，用于快速查看 M01/M02/M01+M02 的体块关系。

- **不是实测、不是三视图、不能用于量取尺寸**；色块是 schematic 着色，连接器/针座按保守包络显示。
- M01 预览板面上的深色三角是 matplotlib 对共面实体的着色/深度伪影；STEP 的 8 个 Body 实体已通过 `isValid` 与 bbox 回读。
- 正式几何以 `hardware/models/step/*.step` 与 `manifest.json` 为准；所有模型仍为 `provisional / NOT FOR FABRICATION`。
