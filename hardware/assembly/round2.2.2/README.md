# HajiVILI-H1 · R2.2.2 C · 星核 H

**NOT FOR FABRICATION · T57 · CAD 单位 mm · 未冻结**

[本地 360° 与图册](results/index.html)　[同尺度对照](results/preview/compare.jpg)　[评审报告](../../../docs/astra-round2.2.2.md)　[运行记录](../../../docs/runs/2026-12-12-codex-astra-r2.2.2-63.md)

在浏览器中打开 `results/index.html`。支持 WebGL 2 和 gzip 解码即可离线查看六面、四处细节、开盖、前组与爆炸状态。拖动旋转，滚轮缩放，Shift 拖动平移。页面内嵌装配与七张本版贴图，图册、品牌资源和报告使用仓库相对路径。

## 交付目录

| 对象 | 入口 |
|---|---|
| 正背投影 | [正面](results/preview/front.jpg) · [背面](results/preview/back.jpg) · [正面光照](results/preview/light-front.jpg) · [背面光照](results/preview/light-back.jpg) |
| 徽记 | [权威源](../../../docs/brand/star-core-h.svg) · [品牌规范](../../../docs/brand/BRAND.md) · [11.5 mm 正标](results/E-star-core-H.svg) · [20 mm 背标](results/E-star-core-H-back.svg) |
| 分层 SVG | [正](results/front-C.svg) · [背](results/back.svg) · [顶](results/top.svg) · [底](results/bottom.svg) · [左](results/left.svg) · [右](results/right.svg) · [帽标](results/caps.svg) |
| STEP | 同原点叠放 [R2.2 机械装配](../round2.2/results/HajiVILI-H1.step)与[本版独立曲线](results/engraving.step)。命名子件见[索引](results/layers.json)。仅支持实体的查看器可直接查看分面 SVG。 |
| 核验 | [结构](results/structure.json) · [图层与细节](results/validation.json) · [渲染输入](results/render.json) · [交付指纹](results/archive.json) |

## 编辑与复核

[star.py](star.py) 直接读取仓库权威路径，统一等比缩放。正背面 SVG 使用 220 × 118 mm 视口，均从各面外侧正读。正面 (u,v) 映射至 (u,v,0)，背面映射至 (220−u,v,40.5)。背面镜向由空间映射处理。标志双环见 `front-star-core-H` 和 `back-star-core-H`，顶带四条横线在 `front-header`。独立徽记 SVG 仅供查看和编辑，不要重复叠放。

[original.py](original.py) 回读已有装配。[cad_reader.py](cad_reader.py) 通过 XCAF 对照命名子件。[validate.py](validate.py) 量取落盘 SVG 的比例、间隔、透明度，匹配空间曲线。[views57.py](views57.py) 使用原装配网格和 SVG 投影光照，[preview.py](preview.py) 将同一网格和贴图嵌入转台。图册中历史标志位置用注释框遮挡，转台只加载本版图层。

沿用 R2.2.1 的 Python 3.10、CadQuery 2.7、OCP 7.9、Shapely 2.1、SciPy、NumPy、CairoSVG、Pillow、g++、OpenMP 及图外说明字体环境。在本目录用 `python3 verify.py` 只读核验交付。浏览器回归用 `python3 check_browser.py`，需要 Playwright 和 Chromium，可设 CHROMIUM。

`bash rebuild.sh` 会重建本版结果。PYTHON 指定 CAD 环境，T57_CACHE 指定临时目录，默认在 /tmp/hajivili-r222。渲染按输入哈希复用。OCCT 重导出可能变更时间戳和着色记录次序，脚本会重写本版校验表。原装配和历版目录均只读。R2.2.1 归档可直接查看，需复现该轮原始构建环境时使用提交 `6e10a62`，含当时的品牌配置和输入指纹。

全部为名义评审数据。未定义雕刻深度，不生成加工文件。
