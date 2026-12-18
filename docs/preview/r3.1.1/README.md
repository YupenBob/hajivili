# R3.1.1 官方 CAD 渲染

**NOT FOR FABRICATION · 翻面 STOP · 2026-12-18**　宣传 / 验收展示用图，不作加工依据。

本目录的 3 张 PNG 与 `manifest.json` 原件来自独立验收分支 `verify2/r3.1.1` @ `0a7de2b`，并经 `verify3/r3.1.1` @ `84f4de5` 交叉核验；源工程提交为 `astra/r3.1.1` @ `13cf769`。复制进 main 只用于 README 与宣传展示。

| 文件 | 尺寸 | 来源 |
|---|---|---|
| `front.png` | 3080 × 1680 | 总装 STEP 正投影；SHA-256 `96df9959…` |
| `back.png` | 3080 × 1680 | 总装 STEP 背投影；完整正读 Yulsoh & Jutzly，SHA-256 `aa85c012…` |
| `hero.png` | 3200 × 1800 | 三分之四透视；SHA-256 `9882aefd…` |
| `manifest.json` | — | 相机、源文件摘要、渲染器与图片 SHA-256 |

三图从 R3 总装 STEP（222 组、617 个组件、319,169 个三角形）重读位姿、曲面与颜色，外饰直接取自正式 `ENGRAVE-FRONT` 的 227 条 LOGO 与 157 条 ART 闭环，按键图标取原 `caps.svg`；未使用旧成品图、额外硬件、屏幕图像或文字覆盖。木纹、光照、阴影与颜色只作显示效果，未赋予实测深度。

两道校验的范围是文件头、依赖、重建字节、手册与预览来源：verify2 报告 `FORMAL 0/16`、`QUICK 0/3` 差异，verify3 交叉复核结论一致。**这不构成实物、试切、机端导入、可读性或加工放行结论**；翻面与加工仍为 STOP。

- [verify2 报告](https://github.com/YupenBob/hajivili/blob/0a7de2bc18c353e9af2a485defe46ec13d08fe48/docs/runs/2026-12-17-verify2-r3.1.1.md)
- [verify3 报告](https://github.com/YupenBob/hajivili/blob/84f4de59018ff34d1edfd872ee6487133d362403/docs/runs/2026-12-17-verify3-r3.1.1.md)
- [R3.1.1 工程报告](https://github.com/YupenBob/hajivili/blob/13cf769d71943632d83e8416d1045c40b71b96f1/docs/astra-round3.1.1.md)
- [图像清单](manifest.json)
