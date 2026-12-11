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
    neck = p.assume_raw("A-L01-05")
    generic = p.assume_raw("A-GLOBAL-01")
    detail = p.assume_raw("A-L01-08")
    layer = p.assume("A-GLOBAL-02")
    conn = p.assume_raw("A-L01-07")

    half_l = L / 2
    half_bar = bar_w / 2
    half_end = W_end / 2
    end_x0, end_x1 = -half_l, -half_l + end_l
    bar_start = half_l - region_l
    trans_l = bar_start - end_x1
    half_neck = neck["neck_width"] / 2

    # S02/S03：连接端耳、窄颈与灯区构成一块 PCB。
    outline = [
        (end_x0, -half_end), (end_x1, -half_end),
        (end_x1, -half_neck), (bar_start, -half_neck),
        (bar_start, -half_bar), (half_l, -half_bar),
        (half_l, half_bar), (bar_start, half_bar),
        (bar_start, half_neck), (end_x1, half_neck),
        (end_x1, half_end), (end_x0, half_end),
    ]
    pcb = cq.Workplane("XY").polyline(outline).close().extrude(t).val()
    body = [pcb]

    led_xs = [bar_start + (i + .5) * region_l / 3 for i in range(3)]
    base_h = stack["base_height"]
    dome_r = led_body_d / 2
    body_h = H - t - base_h - dome_r
    dome_z = H - dome_r
    for lx in led_xs:
        body.append(cyl(lx, led_centers["y"], t, led_base_d, base_h, "Z"))
        body.append(cyl(lx, led_centers["y"], t + base_h, led_body_d, body_h, "Z"))
        dome = cq.Solid.makeSphere(dome_r, cq.Vector(lx, led_centers["y"], dome_z),
                                   angleDegrees1=0, angleDegrees2=90, angleDegrees3=360)
        body.append(dome)

    pitch = conn["pitch"]
    row_half = conn["pins"] * pitch / 2
    pin_z = t + conn["housing_height"] / 2
    connector = [box(end_x0, end_x0 + pitch, -row_half, row_half, t, t + conn["housing_height"])]
    for i in range(conn["pins"]):
        y = (i - (conn["pins"]-1)/2)*pitch
        connector.append(cyl(end_x0 + pitch, y, pin_z, generic["pin_diameter"], conn["length"] + pitch, "-X"))
    half_plug = detail["plug_width"] / 2
    run_end = end_x0 - detail["plug_reach"]
    cable = [
        box(run_end, end_x0, -half_plug, half_plug, t, t + generic["cable_height"]),
        box(run_end, run_end + detail["bend_width"], -half_plug, half_plug,
            detail["bend_low_z"], t + generic["cable_height"]),
    ]
    service_normal = [box(bar_start, half_l, -half_bar, half_bar, H, H + detail["optical_depth"])]
    service_half = detail["service_width"] / 2
    service_maintenance = [
        box(run_end - detail["plug_pull"], run_end, -service_half, service_half, 0, t + detail["service_high"]),
        box(-half_l, half_l, -half_end, half_end, -detail["removal"], 0),
    ]
    mount = [cq.Workplane("XY").polyline(outline).close().extrude(-layer).val()]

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
        check_known("transition_length", L - end_l - region_l, trans_l, source="A-L01-04"),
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
            {"id": "L01-MI-02", "type": "mounting_holes", "positions_mm": None, "status": "unknown"},
        ],
        connector_frames=[
            {"id": "L01-CF-01", "type": "male_pin_header", "pins": conn["pins"], "pitch_mm": pitch,
             "axis": "-X", "position_mm": [end_x0, 0, pin_z], "pin_tip_x_mm": end_x0 - conn["length"]}
        ],
        assumption_ids=sorted(p.used_assumptions | {"A-L01-04", "A-L01-06"}),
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
            "轮廓为连接耳、窄颈与灯区的简化模型。"
        ),
        na_reasons={
            "Motion": "灯板无运动件",
        },
    )
