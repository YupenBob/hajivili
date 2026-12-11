# 哈基维利 V1 元件模型库 · 模型级验证报告（Sol R1）

> 状态：**provisional / NOT FOR FABRICATION**。
> 本报告只证明「生成脚本可复现、STEP 可重读、几何有效、包围盒与 manifest 一致、已知外廓与权威数据一致」。
> **不是实物验证、不是装配级碰撞验证、不是电气验证、不是制造放行。**

- 生成日期：2026-12-11
- 分支：`sol/models-r1`（独立 worktree `/home/ubuntu/hajivili-sol`）
- 数据基线：`d8226d5`（开工时 HEAD；本报告生成时的 HEAD 记录在 `manifest.source_commit`）
- 权威数据：`hardware/components.json`（指纹见 `manifest.data_fingerprint`），本库**未修改任何权威值**
- 模型库根目录：`hardware/models/`

## 1. 环境与依赖

| 项 | 值 |
|---|---|
| OS | Linux x86_64（Ubuntu） |
| Python | 3.10.12 |
| 虚拟环境 | `/home/ubuntu/hajivili-sol/.venv`（已 gitignore，未入库） |
| CadQuery | 2.7.0 |
| cadquery-ocp | 7.9.3.1.1 |
| ezdxf / multimethod / nlopt / casadi | 1.4.5 / 1.12 / 2.11.0 / 3.8.2 |
| 完整快照 | `requirements.lock.txt` |

安装方式（本机 PyPI 只提供 cadquery-ocp 7.9.3.x，而 cadquery 2.7.0 声明 `<7.9`，故拆开安装）：

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install "cadquery-ocp==7.9.3.1.1"
.venv/bin/pip install --no-deps "cadquery==2.7.0"
.venv/bin/pip install "ezdxf>=1.3.0" "multimethod>=1.11,<2.0" "nlopt>=2.9.0,<3.0" \
    runtype casadi path pyparsing trame trame-vtk trame-components trame-vuetify
```

本库用到的 API 子集（实体基元、旋转/平移、STEP 导入导出、包围盒、壳闭合）在 OCP 7.9.3.1.1 +
CadQuery 2.7.0 组合下实测可用。若环境允许 Python ≥3.11，可直接 `pip install cadquery==2.8.0`。

## 2. 生成与校验命令（精确）

```bash
cd hardware/models/src
../../../.venv/bin/python build_all.py            # 全量生成 + 复算 + manifest
cd ..
../../.venv/bin/python tests/check_models.py     # 模型级校验（退出码 0）
../../.venv/bin/python tests/check_repro.py      # 临时目录重生成 + 几何比对
```

生成器行为：导出 `body_step`（Body-only）与 `material_step`（Body+Connector）后**立即重新导入**，
逐实体检查 `isValid()`、壳闭合、体积 > 0；再复算包围盒写入 manifest。任何失败即非零退出，不写伪文件。

本次实际结果：

- `build_all.py`：10 个条目（9 类元件 + 1 个组合装配）全部生成，退出码 0。
- `check_models.py`：**161 项通过 / 0 失败 / 0 警告**。覆盖 STEP 可重读、body/material 包围盒复算、
  body_step 实体数 = Body 包络实体数、material 实体数 = Body+Connector、六类包络齐全、
  not_applicable 原因、assumption 引用、内建尺寸检查、实例化示例、组合接口检查、数据指纹。
- `check_repro.py`：全库在临时目录重新生成，10 项的 body/material 包围盒差 **0.000000 mm**、
  体积差 **0.000000 mm³**、实体数一致 → 可复现。

## 3. 逐项结果

### 3.1 包围盒汇总（body = Body-only；material = Body+Connector）

| ID | 名称 | qty | body bbox (mm) | material bbox (mm) | 实体数 b/m | 尺寸检查 | validation_status |
|---|---|---|---|---|---|---|---|
| M01 | ESP32 30P 开发板 | 1 | 51.1×28.3×4.7 | 51.1×28.3×7.7 | 8/40 | 4/4 | model_level_pass_not_physical_validation |
| M02 | ESP32S 30P 扩展底板 | 1 | 65.8×51.3×12.6 | 65.8×51.3×12.6 | 3/24 | 5/5 | model_level_pass_not_physical_validation |
| M01_M02 | M01+M02 组合装配占位 | 1 | 65.8×51.3×18.3 | 65.8×51.3×18.3 | 11/64 | 3/3 | model_level_pass_not_physical_validation |
| J | PS2 双轴摇杆 | 2 | 33.4×26.8×29.5 | 33.4×31.8×29.5 | 5/11 | 7/7 | model_level_pass_not_physical_validation |
| K | 三针实体按钮 | 8 | 19.9×13.3×14.0 | 24.9×13.3×14.0 | 3/7 | 7/7 | model_level_pass_not_physical_validation |
| L01 | 异形三色灯板 | 1 | 55.7×21.4×12.8 | 60.7×21.4×12.8 | 14/19 | 10/10 | model_level_pass_not_physical_validation |
| A01 | 有源蜂鸣器 | 1 | 18.5×15.6×10.1 | 18.5×19.92×11.6 | 2/9 | 6/6 | model_level_pass_not_physical_validation |
| D01 | 4.0 寸 IPS SPI 屏 | 1 | 108.04×61.74×4.6 | 108.04×61.74×11.7 | 2/18 | 6/6 | model_level_pass_not_physical_validation |
| E01 | PCF8574T 红板 | 1 | 37.0×16.0×4.1 | 42.0×16.0×11.0 | 2/16 | 5/5 | model_level_pass_not_physical_validation |
| P01 | 双 18650 电池盒（仅候选占位） | 1 | 76.2×41.0×20.3 | 99.7×41.0×20.3 | 1/2 | 4/4 | model_level_pass_not_physical_validation |

说明：
- `bbox_mm` 只对应 `body_step`（Body 包络）；`material_bbox_mm` 对应 `material_step`（Body+Connector 材料）。
- 包围盒为导出后**重新导入复算**的值，容差 0.01 mm（仅数值容差，不代表制造公差）。
- 连接器针脚伸出本体的部分只计入 material bbox；线束（Cable）、运动（Motion）、维修（Service）、
  安装（Mount）包络都不计入包围盒。

### 3.2 已知外廓对照 `hardware/components.json`

| 元件 | 对照项 | 结果 |
|---|---|---|
| M01 | 长 51.1 / 宽 28.3 | 一致 |
| M02 | 长 65.8 / 宽 51.3 / 板厚 1.6 / stack_gap 值 12.0 | 一致 |
| M01_M02 | 板间净距 12.0（stack_gap 角色假设）、M01 偏移 4.35（装配链解释） | 记录为假设，不作为实测 |
| J | PCB 33.4 / 26.8 / 0.9、总高 29.5、裙边 25.8 | 一致（手稿值） |
| K | PCB 19.9 / 13.3 / 1.5、总高 14.0、帽径 11.3、下部结构宽 11.9 | 一致（手稿值） |
| L01 | 总长 55.7、连接端宽 21.4、灯条宽 12.8、灯区 35.5、端段 8.6、板厚 1.4、灯体 7.5 / 底缘 8.5 | 一致（手稿值） |
| A01 | PCB 18.5 / 15.6、板厚 1.4 | 一致（早期草图）；8.7 按轴向假设使用 |
| D01 | PCB 108.04 / 61.74、AA 83.52 / 55.68 | 一致（商家标称） |
| E01 | PCB 37 / 16 | 一致（商家标称） |
| P01 | 76.2 / 41 / 20.3（含电池） | 一致（手稿值） |

模型内建检查合计 57 项，全部 pass；明细见 `manifest.components[].checks`。

### 3.3 组合装配 M01_M02

- 整机只应使用这一套组合占位，不得再单独叠加 M01、M02 的 qty（避免重复统计）。
- 组合 bbox = **65.8 × 51.3 × 18.3 mm**；总高 18.3 = M02 板厚 1.6 + 板间净距 12.0 + M01 本体高 4.7。
  权威 `M02.assembly_height` 仍为 `null`，18.3 只是计算值。
- 接口检查（几何复算，非布局判断）：

| 检查 | 结果 | 细节 |
|---|---|---|
| `pin_row_x_alignment` | pass | {'m01_pin_x_start_mm': -13.43, 'm02_socket_first_center_mm': -13.43, 'expected': 'M01 针列中心与 M02 母座孔中心重合（由同一 dx 生成）'} |
| `pin_row_y_alignment` | pass | {'rows_y_mm': [12.7, -12.7], 'note': '两排 ±12.7，M01/M02 同值'} |
| `insertion_depth` | pass | {'socket_top_z_mm': 12.6, 'pin_tip_z_mm': 10.6, 'insertion_depth_mm': 2.0, 'note': '针尾进入母座开口；>0 仅表示几何可插入，不代表接触/电气可靠'} |
| `body_body_vertical_clearance` | pass | {'m01_body_min_z_mm': 13.6, 'm02_body_max_z_mm': 12.6, 'clearance_mm': 1.0, 'note': '不含针/母座（连接器有意插入）；本体之间为正间隙'} |
| `m01_within_m02_footprint` | pass | {'m01_xy_bbox_mm': [[-21.2, -14.15], [29.9, 14.15]], 'm02_xy_bbox_mm': [[-32.9, -25.65], [32.9, 25.65]]} |
| `connector_overlap_is_mating_only` | pass | {'note': 'M01 针/座与 M02 母座的重叠仅发生在插入段，属有意接触，不作干涉', 'm01_conn_z_mm': [10.6, 17.7], 'm02_conn_z_mm': [1.6, 12.6]} |

- 连接器重叠只发生在针尾插入母座的 2.0 mm 段，属**有意接触**，整机干涉检查不得一概判为故障。
- 维修工况另给 M01 上提走廊（20 mm）与 USB 插头走廊（14 mm）。

### 3.4 实例化示例

- `J`：2 个实例，`step/instances_J_examples.step`，22 个实体；同一源实例化 2 个的示例：间距 80 mm 仅用于验证变换与互不重叠，不是整机布局；每个实例可独立平移/绕 Z 旋转，颜色不改变几何。
- `K`：8 个实例，`step/instances_K_examples.step`，56 个实体；同一源实例化 8 个的示例：25 mm 间距仅为验证变换/互不重叠，不是按键簇排布；颜色只是变体标记，不改变几何。R03 的按键簇宽度问题由 Astra 处理。

示例间距是**测试用间距**，不是整机布局，也不构成按键簇排布方案。

## 4. 未知字段（权威值仍为 null，本库未回填）

| 元件 | 字段 | 含义 | 状态 |
|---|---|---|---|
| M01 | `height` | 含针及元件完整高度 | unknown |
| M01 | `pcb` | PCB厚度未测；不得复制M02的1.6 | unknown |
| M01 | `mount_holes` | 四角孔归属待核（手稿画在内框，可能属M01）；孔距未测 | unknown |
| M02 | `assembly_height` | M01+M02+针脚+插头 | unknown |
| M02 | `mount_holes` | 四角孔归属待核（手稿画在内框，可能属M01）；孔距未测 | unknown |
| J | `cap_diameter` | 手稿1.48跨帽体径向，倾向帽径14.8；1.98为旧释读存疑；数值保持null | unknown |
| J | `mount_holes` | 四孔坐标 | unknown |
| J | `motion` | 偏转及下压包络 | unknown |
| K | `solder_protrusion` | 底面焊点最大高度 | unknown |
| K | `travel` | 按压行程 | unknown |
| L01 | `height` | 手稿1.26与侧视1.28两种读法，末位/是否含PCB待实测；保持null | unknown |
| L01 | `led_centers` | 三灯中心坐标；手稿未标注，3.55不能当中心距 | unknown |
| A01 | `height` | 安装总高 | unknown |
| A01 | `mount_holes` | 正视图可见板角孔，孔距/孔径未知 | unknown |
| D01 | `height` | 完整高度及排针 | unknown |
| D01 | `mount_holes` | 四角孔直径和坐标 | unknown |
| D01 | `active_offset` | AA相对PCB偏移 | unknown |
| E01 | `height` | 拨码与垂直排针/插头总高 | unknown |

另有非 dims 类未知：D01 AA 偏移（`active_offset`）、E01 针序/地址/上拉、P01 固定方式、M01/M02 孔归属等，
见 `docs/open-issues.md` 的 O01/O02/O03/O14。

## 5. 临时几何与角色假设（63 条，全部登记在 `assumptions.json`）

规则：`value` 为建模用占位值/尺寸组，`range` 为敏感性范围，`confidence` 为可信度，
`impact` 为影响，`backfill` 为回填方法。**这些值不写回 `components.json`；manifest 逐项引用。**

| id | 元件 | 字段 | 取值 | 范围 | 可信度 | 影响 |
|---|---|---|---|---|---|---|
| `A-GLOBAL-01` | GLOBAL | cable_placeholder | straight_mm=14.0, bend_leg_mm=10.0, height_mm=4.0 | 12.0–16.0 | low | 决定 Cable 包络尺寸；只用于禁占空间，不影响元件本体 |
| `A-GLOBAL-02` | GLOBAL | service_tool_access | 10.0 | 6.0–15.0 | low | Service 维修包络的插入/拔出走廊长度 |
| `A-M01-01` | M01 | pcb_thickness | 1.6 | 1.4–1.8 | low | M01 本体高度、M01/M02 组合总高与针脚插入深度 |
| `A-M01-02` | M01 | pin_tail_below_pcb | 3.0 | 2.5–4.0 | medium | M01 最低点、M02 插座插入深度、组合高度 |
| `A-M01-03` | M01 | esp32_module_size | length=25.5, width=18.0, height=3.1 |  | medium | M01 本体高度、天线净空基准 |
| `A-M01-04` | M01 | micro_usb_receptacle | width=7.5, height=3.0, depth=6.0 |  | medium | USB 插头维修走廊与端面凸出 |
| `A-M01-05` | M01 | pin_pitch | 2.54 | 2.54–2.54 | high | 针列跨度、与 M02 母座对位 |
| `A-M01-06` | M01 | antenna_keepout | depth=15.0, height=5.0, width=18.0 |  | low | 天线端 15 mm 内不得布置木板/金属；影响 Astra 布局与握持区 |
| `A-M01-07` | M01 | mount_holes | null（不建几何） |  | low | Mount 仅给接触面与针脚接口；无孔 |
| `A-M01-08` | M01 | misc_component_height | 1.5 | 1.0–2.5 | medium | M01 本体包络上表面（模组更高，通常不控制） |
| `A-M02-01` | M02 | female_header_height | 11.0 | 8.5–12.0 | low | M01/M02 板间净距、组合高度、针脚插入深度 |
| `A-M02-02` | M02 | stack_gap_role | 12.0 | 8.5–12.9 | low | 组合总高、针脚插入深度、侧向可见缝隙 |
| `A-M02-03` | M02 | m01_pcb_offset_x | 4.35 | 0.0–8.0 | low | M01 在 M02 上的位置、母座排位置、组合外形与端面余量 |
| `A-M02-04` | M02 | vertical_io_header | pins=15, pitch=2.54, y=18.0 |  | low | 底板前沿凸出与线束起点 |
| `A-M02-05` | M02 | dc_jack | width=9.0, height=11.0, depth=11.0 |  | low | 底板端面凸出、插头维修走廊 |
| `A-M02-06` | M02 | usb_c_receptacle | width=9.0, height=3.2, depth=7.5 |  | medium | 端面凸出与插头走廊 |
| `A-M02-07` | M02 | micro_usb_receptacle | width=7.5, height=3.0, depth=5.5 |  | medium | 端面凸出与插头走廊 |
| `A-M02-08` | M02 | mount_holes | diameter=3.2, inset_x=3.5, inset_y=3.5, count=4 |  | low | Mount 包络与 Astra 固定方案；不影响本体 |
| `A-M02-09` | M02 | electrolytic_caps | diameter=6.3, height=11.0, count=2 |  | low | 底板本体最高点（可能高于母座） |
| `A-J-01` | J | total_height_ref | 29.5 | 28.6–29.5 | medium | 摇杆总高、面板开孔深度、整机厚度 |
| `A-J-02` | J | pot_body | width=22.0, axial_top=13.0 |  | low | 本体高度、裙边起点 |
| `A-J-03` | J | skirt_top_z | 20.0 | 18.0–21.0 | low | 裙边高度、帽杆长度、运动枢轴 |
| `A-J-04` | J | skirt_top_diameter | 14.0 | 12.0–16.0 | low | 裙边轮廓、帽杆根部间隙 |
| `A-J-05` | J | cap_diameter | 14.8 | 13.8–15.8 | low | 帽外廓、运动包络、面板开孔 |
| `A-J-06` | J | cap_thickness | 4.5 | 3.5–6.0 | low | 帽杆长度、运动包络 |
| `A-J-07` | J | shaft_diameter | 6.0 | 5.0–7.0 | low | 帽杆与裙边间隙、运动包络 |
| `A-J-08` | J | deflection_deg | 25.0 | 20.0–35.0 | low | Motion 扫掠包络；不是精确运动参数，不得据此宣称精确 |
| `A-J-09` | J | press_travel | 1.0 | 0.5–1.5 | low | Motion 包络高度；不影响静态外廓 |
| `A-J-10` | J | mount_holes | diameter=2.5, inset_x=3.5, inset_y=3.5, count=4 |  | low | Mount 包络；不得用于开孔 |
| `A-K-01` | K | travel | 1.0 | 0.6–1.5 | low | Motion 包络；不是精确行程 |
| `A-K-02` | K | solder_protrusion | 1.0 | 0.5–1.5 | low | 模块最低点、贴板安装间隙 |
| `A-K-03` | K | switch_body | width=11.9, height=7.2 |  | medium | 本体侧面外廓 |
| `A-K-04` | K | cap_center_offset | x=0.0, y=0.0 |  | low | 按键中心与面板开孔位置（Astra 使用） |
| `A-K-05` | K | connector | pins=3, pitch=2.54, length=5.0, housing_height=2.5 |  | medium | Connector 包络与线束起点 |
| `A-L01-01` | L01 | led_centers | bar_start_x=20.2, pitch=11.8333, first_center_x=26.1167 |  | low | 三灯坐标、灯光效果、面板灯窗 |
| `A-L01-02` | L01 | total_height | 12.8 | 12.6–12.8 | low | 灯条总高、面板开孔深度 |
| `A-L01-03` | L01 | led_stack | base_height=2.0, body_height=5.65, dome_radius=3.75 |  | low | 灯珠外廓；灯窗与遮光 |
| `A-L01-04` | L01 | transition_length | 11.6 | 9.0–14.0 | low | 异形轮廓过渡段长度与灯区起点 |
| `A-L01-05` | L01 | contour_lobes | lobe_x0=0.8, lobe_x1=7.8, lobe_half_width=10.7 |  | low | 连接端外廓与安装孔位置 |
| `A-L01-06` | L01 | mount_holes | diameter=2.2, x=4.3, y=7.6, count=2 |  | low | Mount 包络；不得用于加工 |
| `A-L01-07` | L01 | connector | pins=4, pitch=2.54, length=5.0, housing_height=2.5 |  | medium | 连接器包络与线束方向 |
| `A-A01-01` | A01 | body_diameter | 12.0 | 11.0–13.0 | medium | 发声体直径与声孔布置 |
| `A-A01-02` | A01 | body_axial_height | 8.7 | 8.7–9.5 | low | 蜂鸣器总高；面板声孔间隙 |
| `A-A01-03` | A01 | body_offset | x=0.0, y=0.0 |  | low | 本体包络与声孔位置 |
| `A-A01-04` | A01 | mount_holes | diameter=2.0, x=6.5, y=4.5 |  | low | Mount 包络；不得用于加工 |
| `A-A01-05` | A01 | bent_pin | out=4.0, drop=4.0, pitch=2.54, pins=3 |  | low | 连接器包络与模块最低点 |
| `A-D01-01` | D01 | pcb_thickness | 1.6 | 1.4–1.8 | low | 屏幕总厚与面板贴合 |
| `A-D01-02` | D01 | aa_offset | dx=0.0, dy=0.0 |  | low | AA 相对 PCB 的偏移、前框可视区 |
| `A-D01-03` | D01 | panel_height | 3.0 | 2.5–4.0 | low | 屏幕总厚与前框深度 |
| `A-D01-04` | D01 | panel_size | width=86.0, height=57.5 |  | low | 显示叠层外廓 |
| `A-D01-05` | D01 | header | pins=14, pitch=2.54, below_mm=5.5 |  | low | Connector 包络、背部深度 |
| `A-D01-06` | D01 | mount_holes | diameter=3.0, inset_x=3.5, inset_y=3.5, count=4 |  | low | Mount 包络；不得用于加工 |
| `A-D01-07` | D01 | fpc_connector | width=20.0, height=8.0, thickness=2.5 |  | low | 背部包络 |
| `A-E01-01` | E01 | pcb_thickness | 1.6 | 1.4–1.8 | low | 总高 |
| `A-E01-02` | E01 | io_header | pins=8, pitch=2.54, height=11.0, y=5.0 |  | low | 总高与上表面外廓 |
| `A-E01-03` | E01 | i2c_header | pins=4, pitch=2.54, length=5.0 |  | low | 侧向连接器包络 |
| `A-E01-04` | E01 | dip_switch | width=10.0, height=5.0, height_z=2.5 |  | low | 上表面外廓 |
| `A-E01-05` | E01 | mount_holes | null（不建几何） |  | low | Mount 包络 |
| `A-P01-01` | P01 | cable_stub | length=14.0, width=12.0, height=6.0 |  | low | Cable 包络；不构成电气方案 |
| `A-P01-02` | P01 | dc_plug | diameter=5.5, length=9.5 |  | low | Cable/Connector 包络与 M02 DC 座可达性 |
| `A-P01-03` | P01 | mount | null（不建几何） |  | low | Mount 包络 |
| `A-ASM-01` | M01_M02 | usb_access_corridor | length=14.0, width=12.0, height=8.0 |  | low | 维修工况禁占走廊（正常运行不需要） |
| `A-ASM-02` | M01_M02 | m01_removal_lift | 20.0 | 14.0–25.0 | low | 维修工况禁占空间；影响上盖/后盖开启 |

需要 lead 特别裁决的假设（按影响排序）：

1. **A-M02-02 / A-M02-01**：`stack_gap=12` 被当作 M02 板面到 M01 PCB 底面的净距；母座高度取 11.0。
   针尾 3.0 时插入深度 2.0 mm。若实际是普通 8.5 mm 母座，组合总高应改为 14.3 + M01 本体高，且针尾够不到。
2. **A-M02-03**：手稿 `6.28` 被解释为「底板 -X 边到 M01 +X 边的装配链」，得 M01 偏移 +4.35（范围 0–8）。
   这是低可信度解释，不是孔距。
3. **A-J-01/J-02/J-03**：J 的 29.5 总高按「PCB 外缘起量」使用；1.3 / 2.00 分别解释为 PCB 至本体顶面 /
   裙边顶面的轴向位置；帽径 14.8 仅为候选（1.98 旧释读存疑）。
4. **A-J-08/J-09**：偏转 ±25°、下压 1.0 mm 均为占位；Motion 包络是**保守**扫掠，不得据此冻结开孔。
5. **A-L01-02/L01-01**：总高 12.8（候选 12.6/12.8）；三灯按灯区三等分等距占位，LED 中心坐标权威值仍 null。
6. **A-D01-02**：AA 居中只是假设；实测前不得用于前框开孔（垂直边距估算仅 3.03 mm）。
7. **A-A01-02**：`side_dimension=8.7` 被解释为 PCB 顶面至发声体顶面的轴向高度；总高 10.1 为计算值。
8. **A-P01-01/02**：电池盒引线与“圆头插头”仅几何占位，不构成电气兼容或安全证明。

## 6. 六类包络的实现与允许重叠

| 类型 | 文件 | 语义 |
|---|---|---|
| Body | `envelopes/<ID>_body.step` | 实际材料实体（不含连接器针/座） |
| Connector | `envelopes/<ID>_connector.step` | 排针/母座/DC/USB 座等实体 |
| Cable | `envelopes/<ID>_cable.step` | 带假设的线束直角占位（非真实路径） |
| Motion | `envelopes/<ID>_motion.step` | 保守运动扫掠；J=回转包络，K=下压并集 |
| Service | `..._service_normal.step` / `..._service_maintenance.step` | 运行 / 维修两工况分开 |
| Mount | `envelopes/<ID>_mount.step` | 接触面、胶粘区、孔目标区（假设） |

允许的有意重叠（整机检测时不得一概判故障）：

- `Connector` 与 `Body` 在针座/焊盘处；
- `Mount` 接触面/孔目标区与 `Body` 底面；
- `Motion` 与 `Body`/`Connector`（静止位置本身包含在扫掠范围内）；
- M01 针尾与 M02 母座（插入段 2.0 mm）；
- `Cable` 与 `Connector` 的插入端；
- `Service(maintenance)` 与其它包络（只在维修工况生效，不与正常运行同时要求）。

**运行工况**允许接触：Body↔Mount 接触面、配对 Connector 的插入段。其余包络互碰按干涉处理。

## 7. 失败项与过程问题

模型级校验失败项：**无**。

过程中出现并已修正的问题（供复核）：

1. `pip install cadquery==2.7.0` 因 OCP 版本约束失败 → 改用 OCP 7.9.3.1.1 + `--no-deps` 安装（已记录）。
2. `Shape.Closed()` 对实体恒为 False（OCCT 语义）→ 改为检查每个实体的壳 `Shell.Closed()`。
3. M01 排针初版把针从 PCB 上表面向上建了 5.5 mm（bbox 顶到 7.1）→ 改为贯穿针（-3.0…4.1）+ 塑料座（1.6…4.1）。
4. J 运动包络初版只取倾斜截面的 x≥0 半边，漏掉翘起侧（z 上限 29.5 而非 31.08）→ 取倾斜截面与其镜像后回转。
5. L01 灯珠分段（2.0/6.0/3.75）与总高 12.8 不自洽（多出 0.35）→ 改为 2.0/5.65/3.75 半球。
6. E01 总高检查误用 Body-only → 改为 Body+Connector。

## 8. 限制（必须随模型一起传递）

1. 所有尺寸为手稿/商家标称/假设；**无任何实测值**（`measured` 为零）。
2. J 的 Motion、K 的行程、L01 的 LED 中心、D01 的 AA 偏移与孔位、E01 的针序、M01/M02 的孔位与接口位置、
   A01 的声孔与针序、P01 的固定方式均未确定。
3. 异形件（L01、J 裙边、A01、M01 模组）为简化参数化轮廓，不得据此判断外观或下料。
4. 孔目标区（M01/M02/J/L01/A01/D01 部分）为**假设位置**，禁止用于开孔/加工。
5. 未做整机布局、未做装配级碰撞、未做重心/握持/天线实际性能、未做热/电/EMC 验证。
6. 模型级通过 **≠** 实物验证 **≠** 可制造 **≠** 电气安全。
7. P01 仅为候选几何占位（0 装机 + 1 候选），未获教师供电批准前不得用于供电。

## 9. 需要补的输入（按优先级）

| 优先级 | 输入 | 影响 | 责任 |
|---|---|---|---|
| P0 | J：总高起面/前表面口径、裙边、帽径、轴向分段、偏转与下压、四孔 | 面板开孔、厚度预算、Motion | York/ZTY + 卡尺（O04/O14） |
| P0 | D01：AA 偏移、四角孔、板厚/总厚、针序、背光 | 前框开孔与可视区 | 商家资料 + 到货（O01） |
| P1 | M01/M02：板厚、完整高度、四角孔归属与孔距、板间净距、母座高度、接口位置 | 组合高度与固定 | 到货实测（O03） |
| P1 | L01：三灯中心坐标、总高、异形轮廓、两孔位置 | 灯窗与遮光 | 到货实测（O05） |
| P1 | K：行程、焊点凸出、帽中心偏移、针长 | 面板开孔与间隙 | 到货实测（O04） |
| P1 | E01：板厚、针高、针序、地址、上拉 | 安装与电气 | 商家/实物（O02/O08） |
| P2 | A01：总高、发声体直径/偏移、孔位、针序 | 声孔与安装 | 实物（O05） |
| P2 | P01：是否保留候选、固定耳/线长/插头、供电安全 | 是否进入 G2/布局 | 老师（O07） |
| — | Astra：整机布局与装配级碰撞 | G3 | Astra（G1+G2 后） |

## 10. 交付文件

- `src/common.py`、`src/build_all.py`、`src/m01.py`、`src/m02.py`、`src/m01_m02.py`、`src/j.py`、
  `src/k.py`、`src/l01.py`、`src/a01.py`、`src/d01.py`、`src/e01.py`、`src/p01.py`
- `step/`：每个条目 `<ID>_body.step`（Body-only）+ `<ID>_<slug>.step`（Body+Connector）；
  `M01_M02_assembly.step`；`instances_J_examples.step`、`instances_K_examples.step`
- `envelopes/`：六类包络（Service 分 normal/maintenance 两个文件；无实体时写 not_applicable 原因）
- `preview/`：粗略 STL（仅查看）
- `tests/check_models.py`、`tests/check_repro.py`
- `manifest.json`、`assumptions.json`、`README.md`、`requirements.txt`、`requirements.lock.txt`

生成器版本 1.0.0；manifest schema 1.0；全部路径相对 `hardware/models/`。

> 再次声明：本报告为**模型级**结果。未做整机布局、未做装配级碰撞、未做制造放行、未做实物/电气验证；
> 所有导出件保持 `provisional / NOT FOR FABRICATION`。
