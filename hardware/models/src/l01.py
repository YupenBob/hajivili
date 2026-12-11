"""L01 异形三色灯（红黄绿；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓（55.7×21.4 外包）中心为 XY 原点，PCB 底面 z=0，+Z 朝灯面；
+X 沿板长、指向灯条端；连接端（异形 T 形、四针）在 -X。

手稿已裁决的基准：
- 5.57 = 异形 PCB 总长；3.55 = 灯组长条区域长度（不是三灯中心距）；
- 1.28 = 灯条横向宽度（Y）；2.14 = 连接端最大横向外廓（Y）；0.86 = 沿板长的连接端段长；
- 0.86+3.55 ≠ 5.57，剩余 11.6 为过渡段（算术余量，非实测）；
- dims.height=null：12.6/12.8 只作候选假设；LED 中心坐标仍为 null，等距分布只是占位。
轮廓为简化参数化 provisional，不得用 55.7×21.4 外包矩形替代。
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

CID = "L01"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")                        # 55.7
    W_end = p.need("width")                     # 21.4 连接端最大外廓
    bar_w = p.need("light_region_width")        # 12.8 灯条宽
    region_l = p.need("light_region_length")    # 35.5 灯区长度
    end_l = p.need("end_tab_length")            # 8.6 连接端段长
    t = p.need("pcb")                           # 1.4
    led_body_d = p.need("led_body_diameter")    # 7.5
    led_base_d = p.need("led_base_diameter")    # 8.5
    led_centers = p.assume_raw("A-L01-01")
    H = p.assume("A-L01-02")                    # 12.8 候选总高
    stack = p.assume_raw("A-L01-03")
    trans_l = p.assume("A-L01-04")              # 11.6
    lobes = p.assume_raw("A-L01-05")
    holes = p.assume_raw("A-L01-06")
    conn = p.assume_raw("A-L01-07")

    half_l = L / 2
    half_bar = bar_w / 2
    half_end = W_end / 2
    band_x0 = -half_l
    band_x1 = half_l
    end_x0 = -half_l
    end_x1 = -half_l + end_l
    trans_x0 = end_x1
    trans_x1 = end_x1 + trans_l
    bar_start_u = L - region_l                 # 20.2
    assert abs(trans_x1 - (-half_l + bar_start_u)) < 0.01, "过渡段与灯区起点不衔接"

    # ---- Body：异形 PCB（板带 + 连接端上下耳 + 双侧过渡楔） + 三灯 ----
    body = [box(band_x0, band_x1, -half_bar, half_bar, 0.0, t)]
    for sy in (1, -1):
        # 连接端上下耳（最大外廓 21.4）
        y_a, y_b = sy * half_bar, sy * half_end
        body.append(box(end_x0, end_x1, min(y_a, y_b), max(y_a, y_b), 0.0, t))
        # 过渡楔：从 10.7 收到 6.4
        tri = (
            cq.Workplane("XY")
            .polyline([(trans_x0, sy * half_bar), (trans_x0, sy * half_end), (trans_x1, sy * half_bar)])
            .close()
            .extrude(t)
        )
        body.append(tri.val())

    led_xs = [led_centers["first_center_x"] + i * led_centers["pitch"] - half_l for i in range(3)]
    base_h = stack["base_height"]
    body_h = stack["body_height"]
    dome_r = stack["dome_radius"]
    dome_z = t + base_h + body_h
    for lx in led_xs:
        body.append(cyl(lx, 0.0, t, led_base_d, base_h, "Z"))
        body.append(cyl(lx, 0.0, t + base_h, led_body_d, body_h, "Z"))
        dome = cq.Solid.makeSphere(dome_r, cq.Vector(lx, 0.0, dome_z),
                                   angleDegrees1=0, angleDegrees2=90, angleDegrees3=360)
        body.append(dome)

    # ---- Connector：-X 端 1×4 侧向排针 ----
    connector = [
        box(end_x0, end_x0 + 2.54, -5.08, 5.08, t, t + conn["housing_height"]),
    ]
    pin_ys = [-3.81, -1.27, 1.27, 3.81]
    for py in pin_ys:
        connector.append(cyl(end_x0 + 2.54, py, t + 1.25, 0.64, conn["length"] + 2.54, "-X"))

    # ---- Cable：-X 出线直角占位（假设） ----
    cable = [
        box(end_x0 - 14.0, end_x0, -5.5, 5.5, t, t + 4.0),
        box(end_x0 - 14.0, end_x0 - 10.0, -5.5, 5.5, -8.5, t + 4.0),
    ]

    # ---- Service ----
    service_normal = [
        # 灯光出射净空（正常运行；仅元件级，不是面板灯窗设计）
        box(-half_l + bar_start_u, half_l, -half_bar, half_bar, H, H + 5.0),
    ]
    service_maintenance = [
        # 排线插拔走廊（-X）
        box(end_x0 - 22.0, end_x0 - 14.0, -6.0, 6.0, 0.0, t + 5.0),
        # 模块拆卸走廊：假设从背面 -Z 退出
        box(-half_l, half_l, -half_end, half_end, -12.0, 0.0),
    ]

    # ---- Mount：底面接触面 + 两孔目标区（假设） ----
    mount = [box(-half_l, half_l, -half_end, half_end, -0.1, 0.0)]
    for sy in (1, -1):
        mount.append(cyl(-half_l + holes["x"], sy * holes["y"], -0.1, holes["diameter"], t + 0.2, "Z"))

    body_bb = compound(body).BoundingBox()
    checks = [
        check_known("pcb_total_length", 55.7, L, source="components.json length"),
        check_known("connector_end_width", 21.4, W_end, source="components.json width"),
        check_known("light_bar_width", 12.8, bar_w, source="components.json light_region_width"),
        check_known("light_region_length", 35.5, region_l, source="components.json light_region_length"),
        check_known("end_tab_length", 8.6, end_l, source="components.json end_tab_length"),
        check_known("pcb_thickness", 1.4, t, source="components.json pcb"),
        check_known("total_height_assumed", H, body_bb.zmax - body_bb.zmin,
                    source="A-L01-02（候选 12.8，dims.height 仍为 null）"),
        check_known("led_body_diameter", 7.5, led_body_d, source="components.json led_body_diameter"),
        check_known("led_base_diameter", 8.5, led_base_d, source="components.json led_base_diameter"),
        check_known("led_pitch_assumed", led_centers["pitch"], led_centers["pitch"], tol=0.0,
                    source="A-L01-01"),
    ]

    return Component(
        id="L01",
        name="异形三色灯板",
        slug="traffic_light_module",
        qty=1,
        local_frame={
            "origin": "异形 PCB 外包矩形中心（55.7×21.4），PCB 底面 z=0",
            "axes": {
                "+X": "沿板长，指向灯条端",
                "+Y": "板宽方向（连接端外凸方向）",
                "+Z": "朝灯面",
            },
            "notes": "连接端在 -X；实际装机时整块旋转 180°，正面灯序为红黄绿。轮廓为简化 provisional，不等于最终异形板。",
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
                "id": "L01-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W_end, 3)],
            },
            {
                "id": "L01-MI-02",
                "type": "mounting_holes_assumed",
                "count": holes["count"],
                "diameter_mm": holes["diameter"],
                "positions_mm": [
                    [round(-half_l + holes["x"], 3), round(sy * holes["y"], 3)] for sy in (1, -1)
                ],
                "status": "assumed_not_measured",
                "note": "手稿连接端两孔，坐标/孔径未标注；不得用于加工（A-L01-06）",
            },
        ],
        connector_frames=[
            {
                "id": "L01-CF-01",
                "type": "male_pin_header",
                "pins": conn["pins"],
                "pitch_mm": conn["pitch"],
                "axis": "-X",
                "position_mm": [round(end_x0, 3), 0.0, round(t + 1.25, 3)],
                "pin_tip_x_mm": round(end_x0 - conn["length"], 3),
                "note": "G/Y/R/GND 四针；针序按手稿，电气未验证",
            }
        ],
        assumption_ids=[
            "A-L01-01", "A-L01-02", "A-L01-03", "A-L01-04",
            "A-L01-05", "A-L01-06", "A-L01-07", "A-GLOBAL-01",
        ],
        source_paths=[
            "hardware/components.json",
            "14_放大/14-02_尺寸图-ESP32扩展板与各模块.jpg",
            "03_三色LED交通灯模块/03-01_三色LED交通灯-正面.jpg",
            "03_三色LED交通灯模块/03-02_三色LED交通灯-斜侧.jpg",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W_end, 4), round(t, 4)],
            "note": "外包尺寸来自 components.json；异形轮廓为简化 provisional",
        },
        notes=(
            "灯区长度 35.5 不是三灯中心距；LED 中心坐标为 null，模型按灯区三等分等距占位。"
            "过渡段 11.6 = 55.7-8.6-35.5 的算术余量。总高 12.8 只是候选假设。"
            "轮廓为简化 T 形 + 过渡楔，不得据此下料。"
        ),
        na_reasons={
            "Motion": "灯板无运动件",
        },
    )
