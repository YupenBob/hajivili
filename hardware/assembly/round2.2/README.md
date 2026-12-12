# HajiVILI-H1 · T47 参数化装配与图层

**NOT FOR FABRICATION · mm · 可逆概念，未冻结**

[打开离线转台与 12 张评审图](results/index.html) · [中文报告](../../../docs/astra-round2.2.md) · [机械 STEP](results/HajiVILI-H1.step) · [空间曲线 STEP](results/engraving.step) · [C14 回退](../round2.1/results/C14.step) · [运行清单](../../../docs/runs/2026-12-12-codex-astra-r2.2-63.md)

下载本分支后在浏览器中直接打开 `results/index.html`。WebGL 2 转台内嵌装配网格与贴图，无网络依赖。拖动、滚轮、Shift 拖动可旋转、缩放、平移。切到“正”后点 A / B / C 看差异。开盖、前组、爆炸均可转动。静态图、源文件与报告用相对链接，保留目录结构。无 WebGL 2 时可看 [光照图](results/preview/light-front.jpg)、[正面图](results/preview/front.jpg)、[背面图](results/preview/back.jpg)、[四侧](results/preview/sides.jpg)、[开盖](results/preview/inside.jpg) 和 [爆炸图](results/preview/explode.jpg)。

## 编辑入口

| 文件 | 修改处与约定 |
|---|---|
| [unit.py](unit.py) | 读取 [R2.1 concept.py](../round2.1/concept.py) 的 C14 和 Sol 分体 STEP。CASES 为四档方柱试案，FINAL、BX、BY、CHAMFER 为推荐壳体与紧固组。正视左上角为原点，X 右，Y 下，Z 入壳。固定 C14 机身与操控参数。 |
| [graphics.py](graphics.py) 与 [pixels.py](pixels.py) | 分面构图、同源超椭圆、原三叶草曲线变换、字形位图与景物地图。编辑后重建会覆盖本目录生成物，手工调整 SVG 时请另存。所有字形均自绘。SVG 采用数值视口，宽高为预览像素，未给切割层、雕刻深度或工艺参数。 |
| [curves.py](curves.py) 与 [层索引](results/layers.json) | 将 SVG 同一组闭合路径放在实际外表面，空间线框以命名子件独立控制。把装配与曲线文件按同原点导入支持 STEP 曲线子件的查看器。仅能显示实体的查看器会隐藏曲线，可直接查 SVG。四侧双线取机壳实际闭环，侧视 SVG 是平行投影。 |
| [geometry.py](geometry.py) 与 [light.cpp](light.cpp) | 与 STEP 导出采用同一实体列表，保留走线占位，剔除分析用 Motion、Normal、Service、Mount。OCCT 三角化，逐顶点校验侧壁，CairoSVG 以每 mm 16 像素栅格化透明度。光源、木纹、材质反射与承影面仅供视觉模拟。 |
| [studio.py](studio.py) 与 [proofs.py](proofs.py) | 输出对应装配的相机视图、转角局部、同角度 A/B/C、原版与新版、标志/字形细节。Noto Sans CJK、DejaVu Sans 只用于图外说明。旧版正面加载原 C14-A.svg，统一帽标、照明和空白屏以比较构图。 |
| [turntable.py](turntable.py) 与 [orbit.html](orbit.html) | 生成浏览器入口。WebGL 用同一份三角面和纹理，简化了软阴影与反射。两套渲染器使用固定的 C14 三轴长度和同一套分面坐标。 |
| [section_check.py](section_check.py)、[evidence.py](evidence.py)、[verify_archive.py](verify_archive.py) | 角柱偏移与截面、STEP 回读、C14 一致性、图案间距、品牌字串、曲线、转台贴图及归档校验。以 [archive.json](results/archive.json) 核对提交版本。 |

[正面 A](results/front-A.svg) 取消控制区装饰。[正面 B](results/front-B.svg) 为默认推荐，CAD 关掉 `front-flank` 即 A。[正面 C](results/front-C.svg) 在 B 上加载 [option-C.step](results/option-C.step) 的 `front-controls`。其余图层共用。[原稿](../../../docs/references/r2/clover-logo.svg) · [单色](results/monochrome.svg) · [字标](results/wordmark.svg) · [微景](results/scene.svg) · [背面](results/back.svg) · [顶](results/top.svg) · [底](results/bottom.svg) · [左](results/left.svg) · [右](results/right.svg) · [帽标](results/caps.svg)。帽标单独附在帽面，属于功能示意。

各面以从外面看为正读。二维局部坐标 (u,v) 到装配 (X,Y,Z) 的映射如下。侧带的四个边界环沿真实曲面延伸。立面图不作为展开图。

| 面 | 空间坐标 |
|---|---|
| 正、帽面 | (u, v, 0)、(u, v, −2.5) |
| 背 | (220−u, v, 40.5) |
| 顶、底 | (u, 0, 40.5−v)、(u, 118, v) |
| 左、右 | (0, u, v)、(220, 118−u, v) |

## 复算

沿用 [Sol 验收环境](../../models/README.md) 和 [R2.1](../round2.1/README.md)。本次 Python 3.10.12、CadQuery 2.7.0、OCP 7.9.3.1、NumPy 2.2.6、SciPy 1.15.3、Shapely 2.1.2、Pillow 12.3.0、CairoSVG 2.9.1。系统需 libcairo、g++ C++17 / OpenMP 和上述评审字体。只读已有元件库。检查不需要重新生成 Sol 文件。

```bash
cd hardware/assembly/round2.2
export PYTHON=/tmp/hajivili-codex-r1-venv/bin/python
export PYTHONPATH=/tmp/r22-deps:/tmp/r21-deps
export OPENBLAS_NUM_THREADS=1
"$PYTHON" evidence.py
"$PYTHON" verify_archive.py
env -u PYTHONPATH python3 check_browser.py
```

示例是本轮临时环境路径，可换为装有这些版本的 Python。浏览器回归另需 Playwright 和 Chromium，可通过 CHROMIUM 指定路径。完整重建用 `bash rebuild.sh`，保留装配只重做曲线、图册和检查用 `bash rebuild.sh views`。临时网格、共享库、贴图放在 `/tmp/hajivili-t47`，不要在同一临时目录并发启动两套重建。OCCT 时间戳会影响 STEP 字节，重建生成新的哈希清单，实体回读和几何指标另查。图层设计、强度和配合须经 G2、G2b 与教师审核。
