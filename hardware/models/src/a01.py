"""A01 有源蜂鸣器（TMB12A05 类；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝发声体；
+X 沿 PCB 长边指向 3 针连接边；针先向上弯起，末段沿 +X。

components.json 只有 18.5×15.6（早期草图）与 1.4 板厚；8.7 为侧视轴向标注（基准待核），
不是直径；总高 null。发声体直径、总高、孔位均用显式假设。
"""

from __future__ import annotations

from common import (
    Component,
    Params,
    box,
    check_known,
    compound,
    cyl,
    reference_face,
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
    detail = p.assume_raw("A-A01-06")
    generic = p.assume_raw("A-GLOBAL-01")
    bent = p.assume_raw("A-A01-05")

    half_l, half_w = L / 2, W / 2
    cx, cy = off["x"], off["y"]

    # ---- Body：PCB + 发声体 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(cyl(cx, cy, t, body_d, body_h, "Z"))
    # 声孔坐标/直径未知，不建声孔（避免伪造位置）

    pitch = bent["pitch"]
    y_span = bent["pins"] * pitch / 2
    pin_x = half_l - pitch / 2
    pin_z = t + bent["pin_z_above_pcb"]
    pin_tip = half_l + bent["out"]
    connector = [box(half_l - pitch, half_l, -y_span, y_span, t, t+generic["housing_height"])]
    for i in range(bent["pins"]):
        y = (i-(bent["pins"]-1)/2)*pitch
        connector.append(cyl(pin_x, y, t, generic["pin_diameter"], pin_z-t))
        connector.append(cyl(pin_x, y, pin_z, generic["pin_diameter"], pin_tip-pin_x, "X"))
    half_plug = detail["plug_width"]/2
    half_height = detail["plug_height"]/2
    plug_end = pin_tip + detail["plug_length"]
    cable = [box(pin_tip, plug_end, -half_plug, half_plug, pin_z-half_height, pin_z+half_height)]
    service_normal = [box(cx-body_d/2, cx+body_d/2, cy-body_d/2, cy+body_d/2,
                          t+body_h, t+body_h+detail["acoustic_depth"])]
    service_maintenance = [
        box(plug_end, plug_end+detail["pull"], -half_plug, half_plug, pin_z-half_height, pin_z+half_height),
        box(-half_l, half_l, -half_w, half_w, -detail["removal"], 0),
    ]
    mount = [reference_face(p, L, W)]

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
                "+X": "PCB 长边方向，指向三针出线边",
                "+Y": "PCB 宽边方向",
                "+Z": "朝发声体",
            },
            "notes": "发声体中心按 PCB 中心占位（实际偏移未知）；三针末段沿 +X。",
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
            {"id": "A01-MI-02", "type": "mounting_holes", "positions_mm": None, "status": "unknown"},
        ],
        connector_frames=[
            {"id": "A01-CF-01", "type": "bent_male_pin_header", "pins": bent["pins"], "pitch_mm": pitch,
             "axis": "+X", "position_mm": [half_l, 0, pin_z], "pin_tip_x_mm": pin_tip,
             "note": "末段沿板面，极性与针序待核。"}
        ],
        assumption_ids=sorted(p.used_assumptions | {"A-A01-04"}),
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
            "发声体直径取 12 mm 占位。声孔坐标/针序/驱动电流未定。"
        ),
        na_reasons={
            "Motion": "蜂鸣器无运动件（发声体不建模振动位移）",
        },
    )
