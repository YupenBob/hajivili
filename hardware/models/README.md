# 元件模型交付契约

本目录的参数化模型由 Sol 维护，供 Astra 复核和集成。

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

# Sol R1 交付

9 类元件、M01/M02 组合及 J/K 实例。文件按 mm 生成，STEP 与 STL 文件头均写入 **provisional / NOT FOR FABRICATION**。

| 路径 | 内容 |
|---|---|
| `src/` | 可编辑的 CadQuery / OCCT 参数化源，`build_all.py` 为生成入口 |
| `step/` | `*_body.step` 为 Body-only，材料 STEP 为 Body + Connector；包含 `M01_M02_assembly.step` 及 J/K 实例 |
| `envelopes/` | 六类包络；Service 分为 `normal`、`maintenance` |
| `preview/` | 粗略 STL 预览，仅供查看 |
| `manifest.json` | 文件、局部基准、接口、尺寸来源及几何统计 |
| `assumptions.json` | 临时几何、未知项、可信度与回填方法 |
| `validation.md` | 独立复核结果、名义外廓和实物复核清单 |

## 生成与校验

以下命令在仓库根目录执行。本次验证使用 Linux aarch64、Python 3.10.12、CadQuery 2.7.0 和 cadquery-ocp 7.9.3.1.1。此平台上的锁定 OCP 版本超出 CadQuery 2.7.0 声明的 `<7.9` 依赖区间，安装命令固定实际测试的组合；`pip check` 会报告该项版本不匹配。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --no-deps -r hardware/models/requirements.lock.txt
.venv/bin/python hardware/models/src/build_all.py
.venv/bin/python hardware/models/tests/check_models.py
.venv/bin/python hardware/models/tests/check_repro.py
```

`build_all.py --out /tmp/models-repro` 可另行生成供比对的输出。`--only M01` 生成局部调试输出，清单标 `partial`；建议与独立 `--out` 同用。清单的 CAD 路径以清单所在目录为基准，原始证据通过相对路径回链到仓库。 `source_commit` 记录运行时的 Git HEAD。

## 接入和碰撞

- 以 `body_step` / `material_step` 查看实体。在组合装配使用 `M01_M02`，避免重复取独立板。P01 只计候选几何。
- 从元件朝正面的基准使用 `R = diag(1,-1,-1)`（绕局部 X 旋转 180°）。J、K、A01 本轮的连接器均从局部 +X 短边出线。实际放置以 `connector_frames` 为准。
- 运行检查材料、Cable、Motion 与 `Service/normal`，维修时单独检查 `Service/maintenance`。Mount 薄体是参考面，胶区只适用于 K 的当前占位。孔位待测的元件没有加工孔或孔目标坐标。
- D01 的 AA 尺寸取商家值，`active_area.known_offset_mm=null`；`center_offset_mm` 为便于分析的名义假设。
- 几何校验只证明模型可读、边界一致、名义配合可复算。实物复核由 G2 处理，G1 状态由 lead 验收。
