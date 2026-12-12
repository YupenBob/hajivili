# HajiVILI-H1 · T54 正背面与独立雕刻层

**NOT FOR FABRICATION · mm · R2.2.1 · 未冻结**

[离线 360° 与图册](results/index.html) · [同尺度比较](results/preview/compare.jpg) · [三叶草对照](results/preview/clover.jpg) · [评审报告](../../../docs/astra-round2.2.1.md) · [运行清单](../../../docs/runs/2026-12-12-codex-astra-r2.2.1-63.md)

在支持 WebGL 2 和 gzip 解码的浏览器中打开 `results/index.html`。点击正、背或三个局部，切换两代 C，位置和倍率保持一致。拖动旋转，滚轮缩放，Shift 拖动平移。可查看开盖、前组或沿 Z 拆开的五组。转台内嵌网格和图层，图册及工程链接依赖仓库相对路径。静态入口有[正面](results/preview/front.jpg)、[背面](results/preview/back.jpg)、[四侧](results/preview/sides.jpg)、[正面光照](results/preview/light-front.jpg)和[背面光照](results/preview/light-back.jpg)。

## 编辑与叠放

只需把 [R2.2 原装配](../round2.2/results/HajiVILI-H1.step)与[本轮整套曲线](results/engraving.step)按同原点导入支持 STEP 线框和命名子件的查看器。C 的短弧和方向标已在 `front-controls` 内。叠放旧版雕刻或 `option-C.step` 会重复显示。曲线不切削实体。只显示实体的查看器中请改看 SVG。[图层索引](results/layers.json)列出每组标签、闭环数、边数和长度。

| 编辑对象 | 文件与用法 |
|---|---|
| 构图 | [palette.py](palette.py) 控制 `FRONT_SCALE`、`BACK_SCALE`、字格 `TYPE`、`BACK_TYPE`、字距 `TRACK`、铭牌和线条。保留 [R2.2 自绘字库](../round2.2/pixels.py)及[原场景](../round2.2/graphics.py)。SVG 的命名组可在 Inkscape 单独开关。手改副本请另存，重建会覆盖本目录生成物。 |
| 六面和按键 | [正](results/front-C.svg) · [背](results/back.svg) · [顶](results/top.svg) · [底](results/bottom.svg) · [左](results/left.svg) · [右](results/right.svg) · [帽标](results/caps.svg)。二维坐标以各面从外看左上为原点，数值视口对应 mm，文件宽高为预览像素。 |
| 品牌 | [emblem.py](emblem.py) 读[原始三叶草](../../../docs/references/r2/clover-logo.svg)。[前标](results/clover-front.svg)、[背标](results/clover-back.svg)分别含 `clover-outline` 与 `clover-veins`。外环使用 evenodd 透明内孔，保留两层即可见完整图形。[正面像素字标](results/wordmark.svg)已转路径。 |
| 仅对照 | [深色叶柄](results/proof-dark-stem.svg)与[移除标志](results/proof-no-logo.svg)只出现在顶带对照，旧样直接读取 [R2.2 C](../round2.2/results/front-C.svg) 和[原背面](../round2.2/results/back.svg)。 |
| 空间映射 | [layer_step.py](layer_step.py) 复用 [curves.py](../round2.2/curves.py)。正面 (u,v,0)，帽标 (u,v,−2.5)，背面 (220−u,v,40.5)，顶 (u,0,40.5−v)，底 (u,118,v)，左 (0,u,v)，右 (220,118−u,v)。侧带沿壳体取四条真实闭环，侧面 SVG 仅作正投影。 |
| 生成与核验 | [lineage.py](lineage.py) 锁定原稿、基线档案和硬件，回读 STEP 并复用 Sol 实体。[plates.py](plates.py) 调用 R2.2 的 [CPU 光照](../round2.2/light.cpp)。[showcase.py](showcase.py) 与 [review.html](review.html) 打包转台。[inspect_layers.py](inspect_layers.py) 检查图形与空间坐标。[verify.py](verify.py) 独立解包比对。 |

## 复算

沿用 [R2.2 环境](../round2.2/README.md)及已归档的 Sol 模型。此次使用 Python 3.10、CadQuery 2.7、OCP 7.9、NumPy 2.2、SciPy 1.15、Shapely 2.1、Pillow 12.3、CairoSVG 2.9。光照图另需 libcairo、g++ C++17、OpenMP、Noto Sans CJK 和 DejaVu Sans。系统字体仅用于图外说明。不要用 Python 的 -O 模式运行断言检查。

在本目录按需运行。第一条只读归档，第二条重算图层指标，第三条从原装配开始重建全部评审件，最后一条用 Playwright 和 Chromium 离线测试。可用 PYTHON、CHROMIUM 环境变量指定各自可执行文件。

```bash
python3 verify.py
python3 inspect_layers.py
bash rebuild.sh
python3 check_browser.py
```

[归档校验表](results/archive.json)对应提交的 25 个结果文件。重建在 `T54_CACHE` 指定的目录缓存临时网格、渲染器与贴图，默认 `/tmp/hajivili-t54`。OCCT 重导出会改变时间戳、着色记录顺序及文件哈希，脚本最后重新登记指纹。几何一致性以 [STEP/网格](results/structure.json) 和 [路径回读](results/validation.json) 为准。保留 [C14](../round2.1/README.md) 与 [R2.2](../round2.2/README.md) 独立回退。无加工文件、雕刻深度或实测放行。
