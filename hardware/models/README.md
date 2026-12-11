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