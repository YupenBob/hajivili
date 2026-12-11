# 元件模型交付契约（待实现）

本目录目前仅有规范，尚无任何已生成模型。Sol 实现，Astra 消费。

建议目录：src/（生成器）、step/（实体）、envelopes/（包络）、preview/（预览）、manifest.json、assumptions.json、validation.md、依赖锁定文件及生成命令说明。路径可变更，但manifest须准确引用。禁止空文件或伪STEP充当交付。

## 坐标与实例
各元件采用右手CAD局部坐标，单位mm：PCB几何外廓中心在XY原点，PCB底面z=0，+Z朝元件面；局部+X优先沿主要出线边外法向，若多接口/异形板则明确描述并记录所有接口轴向。电池盒等无PCB者取底部包围盒中心和底部平面。另提供与整机正面观察X右/Y下/Z向内基准的刚体变换约定；不以镜像代替旋转，避免左/右翻转错误。屏幕活动显示区单独记录，不能默认居中。
M01/M02独立实体与组合装配分别记录，整机只选一套占位。J/K同一模型实例化，颜色不影响几何（若实物差异则标记）。每个部件可独立变换。

## Manifest 最小字段
schema_version、units、generator_version、source_commit、components数组；每项包含id（与BOM一致）、status（provisional/verified_dimensions等明确含义）、source_paths、local_frame、body_step、envelopes（Body/Connector/Cable/Motion/Service/Mount分别提供路径或not_applicable及原因）、bbox_mm（min/max）、mounting_interfaces、connector_frames、motion_parameters、assumption_ids、validation_status。所有文件路径相对本目录且存在；临时几何必须可追溯至假设，不得写回权威实测值。
安装接口、维修包络和实际实体允许按功能有意重叠；不可在整机检测时把所有包络互碰一概判定为故障。运行/维修工况分开，明确允许接触。

## 验收
生成脚本真实运行且可复现；已知外廓在数值导出容差内匹配原数据（数值容差不代表制造公差）；几何有效、STEP可重读；报告包围盒和未知字段；全部9类有记录，缺失实体须显式标记。提供快速预览及最少一个实例化示例。模型级通过不代表最终装配/电气/制造放行。
---

# 已实现（Sol R1，2026-12-11）

> 所有导出为 **provisional / NOT FOR FABRICATION**。模型级检查通过 ≠ 实物验证、≠ 可制造、≠ 电气安全。

## 目录

| 路径 | 内容 |
|---|---|
| `src/common.py` | 参数只读访问、假设解析、几何基元、STEP/STL 导出与回读、包围盒统计 |
| `src/build_all.py` | 生成入口：导出 STEP → 立即回读校验 → 写包络/预览 → 写 `manifest.json` |
| `src/*.py` | 每类元件一个生成器（M01、M02、M01_M02、J、K、L01、A01、D01、E01、P01） |
| `step/` | 每类 `{ID}_body.step`（**Body-only**，`manifest.body_step`）与 `{ID}_{slug}.step`（Body+Connector 材料，`manifest.material_step`）；`M01_M02_assembly.step` 为组合装配；`instances_*.step` 为实例化示例 |
| `envelopes/` | `{ID}_{body,connector,cable,motion,mount,service_normal,service_maintenance}.step` |
| `preview/` | 粗略 STL 预览（小体积，仅查看，不用于测量） |
| `tests/check_models.py` | 模型级校验：可重读、几何有效、包围盒复算、包络齐全、假设引用、数据指纹 |
| `tests/check_repro.py` | 复现性校验：临时目录整库重生成，逐件比较包围盒/实体数/体积 |
| `manifest.json` | 交付清单（以生成结果为准，路径全部相对本目录） |
| `assumptions.json` | 临时几何与角色假设（含依据/影响/回填/可信度），不得写回权威 JSON |
| `validation.md` | 环境、命令、逐项结果、失败项、限制 |
| `requirements.txt` / `requirements.lock.txt` | 依赖与版本锁定 |

## 生成与校验命令

```bash
# 在仓库根目录创建虚拟环境（.venv 已 gitignore），安装方式见 requirements.txt
cd hardware/models/src
../../../.venv/bin/python build_all.py          # 全量生成 + manifest
cd ..
../../.venv/bin/python tests/check_models.py    # 模型级校验（退出码 0 才算通过）
```

复现到临时目录（不污染仓库）：`python build_all.py --out /tmp/models-repro`。

## 约定

- `manifest.bbox_mm` 只对应 `body_step`（Body 包络），`material_bbox_mm` 对应 `material_step`（Body+Connector 材料）；两者都逐件回读复算。
- 单位 mm；每个元件独立局部坐标：PCB 外廓中心为 XY 原点、PCB 底面 z=0、+Z 朝元件面；
  `+X` 优先指向主出线边，多接口/异形板在 `manifest.local_frame` 与 `connector_frames` 逐接口记录轴向。
- 与整机基准（正面观察 X 右 / Y 下 / Z 向内）的转换只用旋转：`R = diag(1,-1,-1)`（绕局部 X 转 180°），
  禁止镜像。
- 六类包络语义：Body=实体材料；Connector=排针/插座实体；Cable=带假设的线束占位；
  Motion=采样/回转扫掠的**保守**禁占空间；Service=normal（运行）/ maintenance（维修）两工况；
  Mount=孔/接触面/胶粘区。允许按功能有意重叠，整机检测不得一概判故障。
- 未知值保持 `null`；临时值只出现在 `assumptions.json`，manifest 逐项引用 assumption id。

## 结果摘要（详见 `validation.md`）

- 10 个 manifest 条目（9 类元件 + M01_M02 组合），全部 `model_level_pass_not_physical_validation`。
- `check_models.py`：161 项通过 / 0 失败；`check_repro.py`：包围盒差 0.000000 mm、体积差 0.000000 mm³。
- 已知外廓与 `components.json` 在 0.01 mm 数值容差内一致；未知字段保持 null，未回填。
- 63 条临时假设全部登记在 `assumptions.json`，manifest 逐项引用。
- **未修改** `hardware/components.json` / `bom.json` / `gpio-map.json` / 冻结需求。

## 实现状态

| ID | 元件 | STEP | 六类包络 | 状态 |
|---|---|---|---|---|
| M01 | ESP32 30P 开发板 | ✅ | ✅ | provisional，模型级通过 |
| M02 | ESP32S 30P 扩展底板 | ✅ | ✅ | provisional，模型级通过 |
| M01_M02 | 组合装配 | ✅ | ✅ | provisional；接口检查 6 项通过 |
| J | PS2 双轴摇杆 ×2 | ✅ | ✅ | provisional；Motion 为保守回转包络 |
| K | 三针按钮 ×8 | ✅ | ✅ | provisional；Motion 为占位行程 |
| L01 | 异形三色灯 | ✅ | ✅ | provisional；异形轮廓简化、LED 中心为占位 |
| A01 | 有源蜂鸣器 | ✅ | ✅ | provisional；外廓仅早期草图 |
| D01 | 4.0 寸屏 | ✅ | ✅ | provisional；AA 居中为假设 |
| E01 | PCF8574T 红板 | ✅ | ✅ | provisional；针序/地址未知 |
| P01 | 双 18650 电池盒（候选） | ✅ | ✅ | 仅几何候选，0 装机 + 1 候选 |
