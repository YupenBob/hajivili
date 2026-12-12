# T44 · 可逆装配与复算

**NOT FOR FABRICATION · mm · G2 待测，未冻结**

[评审报告](../../../docs/astra-round2.1.md) · [本地交互图册](results/index.html) · [V 基线](../round2/results/V.step) · [C14 装配](results/C14.step) · [运行清单](../../../docs/runs/2026-12-12-codex-astra-r2.1-63.md)

浏览器直接打开图册即可切换视图、选择 A/B/C，在“独立矢量层”中检查图层。图册编号链接至 STEP，表格末列链接至完整碰撞记录。浏览器中勾选的图层只影响查看。需要编辑时打开对应 SVG，或修改 [art.py](art.py) 重建。评审标题位于正面装饰区之外。第 11 层默认隐藏，内面标记按正面投影，仅供检查轴向和通道分区。装饰无深度、物理单位或切割层。

## 复算

从仓库根目录使用 [Sol 验收环境](../../models/README.md) 已安装的 CadQuery 和 [R2](../round2/README.md) 视图依赖。复用库文件，无需执行任何 Sol 建模脚本。另需 SciPy 1.15.3、NumPy 2.2.6、Pillow 12.3.0、g++、librsvg、cairo、Noto Sans CJK 和 DejaVu Sans。此处举例将额外的 SciPy 安装到临时目录，不改动既有环境。

```bash
cd hardware/assembly/round2.1
export PYTHON=/tmp/hajivili-codex-r1-venv/bin/python
export PYTHONPATH="$(mktemp -d)"
"$PYTHON" -m pip install --target "$PYTHONPATH" --no-deps scipy==1.15.3
bash rebuild.sh
```

可单项复算。四案 STEP 与 JSON 已就位时，最后两项可单独检查归档。浏览器测试额外使用系统 Python 的 Playwright 和 Chromium，可通过 CHROMIUM 指定可执行程序。

```bash
"$PYTHON" deliver.py C14
"$PYTHON" search.py
"$PYTHON" boundary.py
"$PYTHON" sections.py
"$PYTHON" illustrate.py
"$PYTHON" gallery.py
"$PYTHON" verify.py
python3 browser_check.py
```

## 文件与口径

- [concept.py](concept.py) 复用 R2 非键组装配、R1 指纹核验和 Sol 分体 STEP。PLANS、Layout 为候选锚点，正面左上原点，X 右、Y 下、Z 向内。任意角的 K 绕局部 X 翻面，绕整机 +Z 旋转，按 A-K-04 反补偿帽心。右组取左组对位板整体转 180°。沿用 LED、声孔、USB 服务窗与主控共架。罩片、圈、面板、键桥、线道均在此参数化。改变变量后需要重新检查，不保证任意组合可装入。
- [packing.cpp](packing.cpp) 和 [search.py](search.py) 做连续角度初筛与真实布尔反例。[搜索记录](results/search.json) 包含 20 个外廓与半径组合、每组 5 个随机种子、12 组分层试算、板限界与屏偏反例。搜索的 J 中心随键组移动，装配再单独移动至 stick_x 让出线端。搜索分值只用于选初值。所有候选实际角度、安装高度与帽心见各 audit 的 assembly 字段。[boundary.py](boundary.py) 检验 C14 角度不变时的临界点，输出 [整机记录](results/boundary.json)。
- [sections.py](sections.py) 给出可变枢轴、裙锥、杆和帽的连续区间极值、九个层位、遮片投影及实体抽查。读 [数据](results/sections.json) 时，分量次序为裙、杆、帽。半径分量为 null 表示该段未进入指定带，整带为 null 表示进入固定方体高度，须重新计算。实测字段仍为 null。[截面图](results/section.svg) 由计算结果生成。
- [deliver.py](deliver.py) 逐对调用 [R2 OCCT 检查器](../round2/audit.py)，保留原始计数、正交集及分类。只有 J/Motion 对前板或圈的整段外包可经局部连续证明细化。coarse_face 为粗包络距离，other_face 为其余功能口最近值，J_face 单列。维护按顺序进行，Service 单独退线另列。STEP 包含实体、插头与线道占位，Motion、Mount、Service/normal 和 Service/maintenance 留在参数模型中，避免遮挡。复读核对闭壳、质心、体积和实体数。OCCT 时间戳和内部次序会变，SHA-256 只绑定当次归档。
- [illustrate.py](illustrate.py) 用 [R2 深度投影](../round2/views.py) 渲染 V 和 C14 装配网格。每份正面示意使用对应 SVG 图层。木纹、灯色、画面与键帽字样为示意。爆炸图以 Z 平移分组，线道在开背图显示。所有 20 张图在 [preview](results/preview/)。[gallery.py](gallery.py) 生成 [数据比较](results/comparison.json) 和 HTML。
- [verify.py](verify.py) 独立复读五份归档，并检查三套图层、20 张预览、姿态、穿插分类、连续区间随机回归和文件边界。[browser_check.py](browser_check.py) 测试本地图册，无网络依赖。

## 假设登记

[资料来源](../../../docs/source-register.md) · [G1 假设](../../models/assumptions.json) · [T37 基线假设](../round2/README.md) · [G2 实测项目](../../../docs/measurement-plan.md)。所有新设计值均为 T44 低可信度试算。尺寸与方向以 CAD 或表中注明的局部基准为准，排版像素、数值容差和采样数只用于显示与计算。S01、S02 为手稿，S04、S05 为商家标称，未使用图像换算孔位。

| 变量 | 依据与基准 | 回填或失效处理 |
|---|---|---|
| 外廓、轴距、板角、层高和线道 | V 架构及 D46，搜索后圆整。壳板 2、角区 16 和指数 3.5 沿用 T37，外部筛选 2 | 实测板厚、插头和框角后重算。线道仅预留空间 |
| 键托 | A-K-04 和 Mount.2。接触垫 4×8，厚度随层差，桥宽 5.6、厚 2、中央脚 3×3。深装试案以半径 5.35 的附加按片预留齐平与行程 | 胶面、焊点、挠度、防转、导向与手感待核。推荐案不加按片 |
| 窗与遮蔽 | A-J-01…11、原始 Body.3…5。J 板底 17.3，面板 R14.25，套合径向留 0.15，背肩 R16.6。轴向扩展 ±0.5，径向另留 0.6。圈口取计算值向上圆整至 0.05 | 两个余量是情景预算。圈材、保持、偏心及回中待 G2/G5。若不足，先换圈或撤回候选 |
| 暗片与质量 | 局部 28×28，方孔边 22.4 让开 22 方体，局部 Z 0.9…3.2，+X 留针位。质量模型沿用 R1 情景 | 圈与暗片材料未知，未独立计重。需称重，复核粘附、翘曲与空间 |
| 装配放行 | 全部未知保持 null。机内无电池或充电。只用创作者认可成品 USB 供电 | 电源与兼容性由创作者确认，焊接、热熔胶和加工由加工负责人负责或指导。不得据本轮制作 |
