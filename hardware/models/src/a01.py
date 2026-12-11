"""A01 有源蜂鸣器（TMB12A05 类；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝发声体；
+X 沿 PCB 长边，3 针弯针在 -Y 长边出线后向下（照片依据）。

components.json 只有 18.5×15.6（早期草图）与 1.4 板厚；8.7 为侧视轴向标注（基准待核），
不是直径；总高 null。发声体直径、总高、孔位均用显式假设。
"""

from __future__ import annotations

import cadquery as cq

from common import (
    Component,
    Params,
    box,
    check_known,
    compound,
    cyl,
)

CID = "A01"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")            # 18.5 早期草图
    W = p.need("width")             # 15.6 早期草图
    t = p.need("pcb")               # 1.4
    body_d = p.assume("A-A01-01")   # 12.0
    body_h = p.assume("A-A01-02")   # 8.7（side_dimension 的角色假设）
    off = p.assume_raw("A-A01-03")
    holes = p.assume_raw("A-A01-04")
    bent = p.assume_raw("A-A01-05")

    half_l, half_w = L / 2, W / 2
    cx, cy = off["x"], off["y"]

    # ---- Body：PCB + 发声体 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(cyl(cx, cy, t, body_d, body_h, "Z"))
    # 声孔坐标/直径未知，不建声孔（避免伪造位置）

    # ---- Connector：-Y 边 3 针弯针（先出线、再向下） ----
    connector = [
        box(-3.81, 3.81, -half_w, -half_w + 2.54, t, t + 2.5),
    ]
    for i in range(bent["pins"]):
        px = (i - 1) * bent["pitch"]
        connector.append(cyl(px, -half_w + 2.54, t + 1.25, 0.64,
                             bent["out"] + 2.54, "-Y"))
        connector.append(cyl(px, -half_w - bent["out"], t + 1.25 - bent["drop"] - 0.15,
                             0.64, bent["drop"] + 0.4, "Z"))

    # ---- Cable：弯针下方出线占位（假设） ----
    cable = [
        box(-6.0, 6.0, -13.0, -7.0, -6.5, -1.9),
        box(-6.0, 6.0, -27.0, -13.0, -6.5, -2.5),
    ]

    # ---- Service ----
    service_normal = [
        # 声音出射净空（仅元件级，不是面板声孔设计）
        box(cx - body_d / 2, cx + body_d / 2, cy - body_d / 2, cy + body_d / 2,
            t + body_h, t + body_h + 5.0),
    ]
    service_maintenance = [
        # 排线/弯针插拔走廊
        box(-7.0, 7.0, -26.0, -8.0, -7.0, 0.0),
        # 模块拆卸走廊：假设从背面 -Z 退出
        box(-half_l, half_l, -half_w, half_w, -12.0, 0.0),
    ]

    # ---- Mount：底面接触面 + 两孔目标区（假设） ----
    mount = [box(-half_l, half_l, -half_w, half_w, -0.1, 0.0)]
    for sy in (1, -1):
        mount.append(cyl(-holes["x"], sy * holes["y"], -0.1, holes["diameter"], t + 0.2, "Z"))
        mount.append(cyl(holes["x"], sy * holes["y"], -0.1, holes["diameter"], t + 0.2, "Z"))

    body_bb = compound(body).BoundingBox()
    checks = [
        check_known("pcb_length", 18.5, L, source="components.json length（早期草图）"),
        check_known("pcb_width", 15.6, W, source="components.json width（早期草图）"),
        check_known("pcb_thickness", 1.4, t, source="components.json pcb"),
        check_known("body_axial_height_assumed", 8.7, body_h, tol=0.001,
                    source="A-A01-02（side_dimension 角色假设）"),
        check_known("body_diameter_assumed", body_d, body_d, tol=0.0, source="A-A01-01"),
        check_known("total_height_assumed", round(t + body_h, 4), body_bb.zmax - body_bb.zmin,
                    source="A-A01-02 + components.json pcb；权威 height 仍为 null"),
    ]

    return Component(
        id="A01",
        name="有源蜂鸣器",
        slug="active_buzzer",
        qty=1,
        local_frame={
            "origin": "PCB 外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "PCB 长边方向",
                "+Y": "PCB 宽边方向（弯针在 -Y）",
                "+Z": "朝发声体",
            },
            "notes": "发声体中心按 PCB 中心占位（实际偏移未知）；3 针弯针 -Y 出线后向下。",
        },
        body=body,
        connector=connector,
        cable=cable,
        motion=None,
        service_normal=service_normal,
        service_maintenance=service_maintenance,
        mount=mount,
        motion_parameters=None,
        mounting_interfaces=[
            {
                "id": "A01-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
            },
            {
                "id": "A01-MI-02",
                "type": "mounting_holes_assumed",
                "count": 4,
                "diameter_mm": holes["diameter"],
                "positions_mm": [
                    [round(sx * holes["x"], 3), round(sy * holes["y"], 3)]
                    for sx in (-1, 1) for sy in (-1, 1)
                ],
                "status": "assumed_not_measured",
                "note": "手稿正视可见板角孔，数量/孔距/孔径未标；四孔为占位，不得用于加工（A-A01-04）",
            },
        ],
        connector_frames=[
            {
                "id": "A01-CF-01",
                "type": "bent_male_pin_header",
                "pins": bent["pins"],
                "pitch_mm": bent["pitch"],
                "axis": "-Y then -Z",
                "position_mm": [0.0, round(-half_w, 3), round(t + 1.25, 3)],
                "out_mm": bent["out"],
                "drop_mm": bent["drop"],
                "note": "极性与针序未确认；仅几何",
            }
        ],
        assumption_ids=[
            "A-A01-01", "A-A01-02", "A-A01-03", "A-A01-04", "A-A01-05", "A-GLOBAL-01",
        ],
        source_paths=[
            "hardware/components.json",
            "14_放大/14-02_尺寸图-ESP32扩展板与各模块.jpg",
            "11_有源蜂鸣器模块/11-01_蜂鸣器-正面.jpg",
            "11_有源蜂鸣器模块/11-02_蜂鸣器-背面.jpg",
            "11_有源蜂鸣器模块/11-03_蜂鸣器-侧面.jpg",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W, 4), round(t, 4)],
            "note": "18.5×15.6 仅早期草图，不是实测",
        },
        notes=(
            "外廓 18.5×15.6 仅早期草图；8.7 是侧视轴向不是直径；总高无证据，用显式假设 10.1。"
            "发声体直径按 TMB12A05 标称 12 占位。声孔坐标/针序/驱动电流未定。"
        ),
        na_reasons={
            "Motion": "蜂鸣器无运动件（发声体不建模振动位移）",
        },
    )
