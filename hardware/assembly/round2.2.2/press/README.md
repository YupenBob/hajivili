# R2.2.2 宣传效果图组

**NOT FOR FABRICATION · 2026-12-12 · 仅宣传/评审，不作加工依据**

- 来源：R2.2.2 品牌提交 `46b5959` 的真实装配、实际分层 SVG/雕刻层与同一 CAD 材质管线。
- 渲染器：`press.py`（CPU 光照；仅改变环境光/承影面/机位，不改产品几何）。
- 生成命令：

```bash
export PYTHON=/tmp/hajivili-codex-r1-venv/bin/python
export PYTHONPATH=/tmp/r22-deps:/tmp/r21-deps
export OPENBLAS_NUM_THREADS=1
$PYTHON -u press.py front back hero desk square mark plaque block
```

| 图 | 尺寸 | 用途 |
|---|---|---|
| `front.jpg` | 2420×1320 | 正面 |
| `back.jpg` | 2420×1320 | 背面 |
| `hero.jpg` | 2560×1440 | 16:9 hero |
| `desk.jpg` | 2400×1600 | 桌面场景 |
| `square.jpg` | 2048×2048 | 1:1 社媒 |
| `mark.jpg` | 2000×1100 | 星核 H 特写 |
| `plaque.jpg` | 2000×1100 | 铭牌特写 |
| `block.jpg` | 2000×1100 | 问号方块特写 |

`manifest.json` 记录每张图的 SHA-256 与尺寸。所有图像对应实际 CAD/雕刻层；没有在图中添加不存在的接口、结构或纹理。
