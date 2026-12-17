# Astra R2.2.1 执行单（Codex `gpt-6.3-astra` / xhigh，接续原 R2.2 会话）

> 只给 Codex CLI 执行；禁止 DSH 替代。**接续原 R2.2 6.3 会话，不新开对话。**

- 角色：Astra（Codex GPT-6.3-Astra）
- 模型/档位：`gpt-6.3-astra` / `xhigh`
- 旧 session：`01a26861-a637-7242-907d-83f1296454a2`（R2.1/R2.2 同一 6.3 会话）
- 工作目录：`/home/ubuntu/hajivili-astra-r2.1`（保留路径续会话）
- 分支：`astra/r2.2.1`（从 main 切换；R2.2 分支/提交保留）
- 基线：R2.2，`hardware/assembly/round2.2/results/HajiVILI-H1.step`、`front-C.svg`、`docs/astra-round2.2.md`
- 任务书：`docs/astra-r2.2.1-brief.md`
- Logo 原稿：`docs/references/r2/clover-logo.svg`
- 回退：C14、R2.2 完整保留

## 核心

C「短弧与方向标」为唯一正式操控区方案；仅美学精修，不重开大规模机械设计。保留机身尺寸、28 mm 转角、超椭圆、内部装配、硬件与无电池供电。重点降低品牌权重：正面三叶草缩至 R2.2 的 60%–70%，改为轮廓/必要线条 + 木材本色留白，不再实心填充；正面字标缩至 70%–80%，铭牌同步缩小；背面三叶草 60%–70%、字标缩小、留白增加、弱化横线/星芒。保留 C 的短弧、方向尖点、中心标记、屏侧星芒、连续外框/屏框、底部像素场景。

## 必须交付

1. C 正式方案下的 R2.2.1 正面/背面最终设计；
2. 正背面三维光照渲染；
3. R2.2 C 与 R2.2.1 同尺度对比；
4. Logo 轻量化处理对照（至少：原实心、轮廓/留白、可选取消正面 Logo）；
5. 六面 + 360° 交互预览；
6. 独立 SVG/CAD 雕刻层、图层一致性/雕刻细节/结构影响复核；
7. 报告、运行清单、模型/session 证据、commit。

## 约束

- 所有渲染必须对应真实参数化几何与实际雕刻层，不得添加工程中不存在的细节。
- 保留准确文字：`HajiVILI-H1`、`HajiVILI_official`、`Yulsoh & Jutzly`、`https://github.com/YupenBob/hajivili`；字形转路径，不使用未授权字体。
- 不修改机械布局/硬件/供电；C14/R2.2 完整回退；不冻结、无加工文件。
- 只提交 `astra/r2.2.1`，不 push main；NOT FOR FABRICATION。
- 额度不足/中断保留 WIP、commit、日志、恢复命令；不得用 DSH 替代。
- 软预算约 90 分钟；先完成整体协调，再精修局部；不要只做单张效果图。
