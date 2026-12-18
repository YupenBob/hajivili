# R2.2.2 宣传效果图组（档案）

**NOT FOR FABRICATION · 2026-12-12 · 验收阶段档案，仅宣传/评审，不作加工依据**

> **现行展示以 R3.1.1 官方渲染为准**：`docs/preview/r3.1.1/front.png`、`back.png`、`hero.png`（由 `verify2/r3.1.1` @ `0a7de2b` 独立核验产出，`verify3/r3.1.1` @ `84f4de5` 交叉核验；源提交 `13cf769`）。本目录还保留一张 R2.2.2 验收阶段的旧背面渲染，带有旧设计者署名，只作历史审计，**不在现行 README / 宣传图中展示或引用**；下面列出的 7 张图不显示背面署名，外形与 R3.1.1 一致，可继续用于外观细节。

- 来源：R2.2.2 品牌提交 `46b5959` 的真实装配、实际分层 SVG/雕刻层与同一 CAD 材质管线。
- 渲染器：`press.py`（CPU 光照；仅改变环境光/承影面/机位，不改产品几何）。
- 生成命令（现行展示用图）：

```bash
export PYTHON=/tmp/hajivili-codex-r1-venv/bin/python
export PYTHONPATH=/tmp/r22-deps:/tmp/r21-deps
export OPENBLAS_NUM_THREADS=1
$PYTHON -u press.py front hero desk square mark plaque block
```

- R2.2.2 的完整 8 图记录仍保留在 `manifest.json`，供审计核对字节；其中旧的背面渲染不属于现行展示集合，本表不列。

| 图 | 尺寸 | 用途 |
|---|---|---|
| `front.jpg` | 2420×1320 | 正面 |
| `hero.jpg` | 2560×1440 | 16:9 hero |
| `desk.jpg` | 2400×1600 | 桌面场景 |
| `square.jpg` | 2048×2048 | 1:1 社媒 |
| `mark.jpg` | 2000×1100 | 星核 H 特写 |
| `plaque.jpg` | 2000×1100 | 铭牌特写 |
| `block.jpg` | 2000×1100 | 问号方块特写 |

`manifest.json` 记录每张图的 SHA-256 与尺寸。所有图像对应实际 CAD/雕刻层；没有在图中添加不存在的接口、结构或纹理。旧背面渲染的旧署名不构成当前设计；R3.1.1 只把它更新为 **Yulsoh & Jutzly**。
