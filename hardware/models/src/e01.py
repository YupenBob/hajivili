"""E01 PCF8574T 红板（provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝元件面；
+X 沿 37 mm 长边；I²C 侧向排针在 -X 端，8 位 I/O 垂直排针在 +Z。

只有 37×16 为商家标称；厚度、针高、针序、地址、上拉全部未知，用显式假设。
"""

from __future__ import annotations

from common import (
    Component,
    Params,
    box,
    check_known,
    compound,
    reference_face,
)

CID = "E01"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")            # 37
    W = p.need("width")             # 16
    t = p.assume("A-E01-01")        # 1.6
    io = p.assume_raw("A-E01-02")
    i2c = p.assume_raw("A-E01-03")
    dip = p.assume_raw("A-E01-04")
    detail = p.assume_raw("A-E01-06")
    generic = p.assume_raw("A-GLOBAL-01")

    half_l, half_w = L / 2, W / 2
    io_span = (io["pins"] - 1) * io["pitch"]
    io_x0 = -io_span / 2
    io_y = io["y"]
    pin_r = generic["pin_diameter"]/2
    housing_h = generic["housing_height"]
    io_margin = io["pitch"]/2
    i2c_margin = i2c["pitch"]/2

    # ---- Body：PCB + 拨码开关 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(box(dip["x0"], dip["x0"] + dip["width"], -half_w + dip["edge_dy"],
                    -half_w + dip["edge_dy"] + dip["height"],
                    t, t + dip["height_z"]))

    # ---- Connector：8 位 I/O 垂直排针 + 4 针 I²C 侧排针 ----
    connector = [
        box(io_x0 - io["pitch"] / 2, io_x0 + io_span + io["pitch"] / 2,
            io_y - io_margin, io_y + io_margin, t, t + housing_h),
    ]
    for i in range(io["pins"]):
        connector.append(
            box(io_x0 + i * io["pitch"] - pin_r, io_x0 + i * io["pitch"] + pin_r,
                io_y - pin_r, io_y + pin_r, t, io["height"])
        )
    i2c_span = (i2c["pins"] - 1) * i2c["pitch"]
    connector.append(
        box(-half_l, -half_l + i2c["pitch"], -i2c_span / 2 - i2c_margin, i2c_span / 2 + i2c_margin,
            t, t + housing_h)
    )
    for i in range(i2c["pins"]):
        py = -i2c_span / 2 + i * i2c["pitch"]
        connector.append(
            box(-half_l - i2c["length"], -half_l + i2c["pitch"],
                py - pin_r, py + pin_r, t + housing_h/2 - pin_r, t + housing_h/2 + pin_r)
        )

    z_top = io["height"] + generic["cable_height"]
    tip = -half_l - i2c["length"]
    exit_x = tip - detail["exit_length"]
    plug_y = detail["side_width"]/2
    z0, z1 = t + (housing_h-detail["side_height"])/2, t + (housing_h+detail["side_height"])/2
    cable = [
        box(io_x0-io_margin, io_x0+io_span+io_margin, io_y-io_margin,
            io_y+io_margin+detail["exit_length"], io["height"], z_top),
        box(exit_x, tip, -plug_y, plug_y, z0, z1),
    ]
    service_normal = []
    service_maintenance = [
        box(exit_x-detail["pull"], exit_x, -plug_y, plug_y, z0, z1),
        box(io_x0-io_margin, io_x0+io_span+io_margin, io_y-io_margin, io_y+io_margin,
            z_top, z_top+detail["pull"]),
        box(-half_l, half_l, -half_w, half_w, t+dip["height_z"], t+detail["top_access"]),
    ]
    mount = [reference_face(p, L, W)]

    body_bb = compound(body + connector).BoundingBox()
    checks = [
        check_known("pcb_length", 37, L, source="components.json length（商家标称）"),
        check_known("pcb_width", 16, W, source="components.json width（商家标称）"),
        check_known("pcb_thickness_assumed", t, t, tol=0.0, source="A-E01-01"),
        check_known("total_height_assumed", io["height"], body_bb.zmax - body_bb.zmin,
                    source="A-E01-02（总高 11.0 为占位）"),
        check_known("io_pin_count", io["pins"], io["pins"], tol=0.0,
                    source="8 位 I/O；针数未标称"),
    ]

    return Component(
        id="E01",
        name="PCF8574T 红板",
        slug="pcf8574t_red_board",
        qty=1,
        local_frame={
            "origin": "PCB 外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "PCB 长边（37 mm），I²C 侧排针在 -X",
                "+Y": "PCB 短边（16 mm）",
                "+Z": "朝元件面（拨码与 I/O 排针）",
            },
            "notes": "I²C 侧向出线；8 位 I/O 垂直向上。针序/地址/上拉未知。",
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
                "id": "E01-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
            },
            {"id": "E01-MI-02", "type": "mounting_holes", "positions_mm": None, "status": "unknown"},
        ],
        connector_frames=[
            {
                "id": "E01-CF-01",
                "type": "vertical_header_assumed",
                "pins": io["pins"],
                "pitch_mm": io["pitch"],
                "axis": "+Z",
                "position_mm": [0.0, io_y, round(t, 3)],
                "top_z_mm": round(io["height"], 3),
                "note": "I/O 针数/顺序未确认；地址拨码与上拉未建模",
            },
            {
                "id": "E01-CF-02",
                "type": "side_header_assumed",
                "pins": i2c["pins"],
                "pitch_mm": i2c["pitch"],
                "axis": "-X",
                "position_mm": [round(-half_l, 3), 0.0, round(t + housing_h/2, 3)],
                "note": "I²C 侧针（VCC/GND/SDA/SCL）顺序未确认",
            },
        ],
        assumption_ids=sorted(p.used_assumptions | {"A-E01-05"}),
        source_paths=[
            "hardware/components.json",
            "docs/source-register.md",
            "docs/open-issues.md",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W, 4), round(t, 4)],
            "note": "X/Y 为商家标称；厚度为假设",
        },
        notes=(
            "仅 37×16 标称；厚度、针高、针序、地址、上拉未知。总高 11.0 为占位。"
            "红板拨码地址、上拉与供电由创作者/商家资料确认；本模型不推断电气。"
        ),
        na_reasons={
            "Motion": "无用户运动件；拨码开关仅维修设定，行程包含在维修走廊内",
            "Service/normal": "正常运行无插拔/访问需求",
        },
    )
