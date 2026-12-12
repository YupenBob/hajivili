"""P01 双 18650 电池盒（仅候选几何占位；provisional / NOT FOR FABRICATION）。

局部坐标：盒体外廓中心为 XY 原点，盒底 z=0，+Z 朝开放面；
+X 为引线出线面（手稿“圆头线”一侧）。

本模型只做几何：不设计电池电路、不接线、不指导充电/改造。0 装机 + 1 候选，
未获创作者供电批准前不得用于供电。
"""

from __future__ import annotations

from common import (
    Component,
    Params,
    box,
    check_known,
    reference_face,
    cyl,
)

CID = "P01"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")    # 76.2
    W = p.need("width")     # 41.0
    H = p.need("height")    # 20.3（含电池，不含线及 DC 头）
    cable_cfg = p.assume_raw("A-P01-01")
    plug = p.assume_raw("A-P01-02")
    service = p.assume_raw("A-P01-04")
    wire_y = cable_cfg["y"]

    half_l, half_w = L / 2, W / 2

    # ---- Body：盒体（含电池的外廓占位） ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, H)]

    # ---- Connector：线末桶形插头（假设 5.5 mm；仅几何） ----
    plug_start_x = half_l + cable_cfg["length"]
    plug_center_x = plug_start_x + plug["length"] / 2
    connector = [
        cyl(plug_start_x, wire_y, H / 2, plug["diameter"], plug["length"], "X"),
    ]

    # ---- Cable：两线出线占位（假设） ----
    cable = [
        box(half_l, half_l + cable_cfg["length"],
            wire_y - cable_cfg["width"] / 2, wire_y + cable_cfg["width"] / 2,
            H / 2 - cable_cfg["height"] / 2, H / 2 + cable_cfg["height"] / 2),
    ]

    # ---- Service ----
    service_normal: list = []
    service_maintenance = [
        # 电池仓上方取放电池（+Z）
        box(-half_l, half_l, -half_w, half_w, H, H + service["lift"]),
        # 插头拔插走廊（+X）
        box(plug_center_x + plug["length"] / 2, plug_center_x + plug["length"] / 2 + service["unplug"],
            wire_y - service["access_width"]/2, wire_y + service["access_width"]/2,
            H/2 - service["access_height"]/2, H/2 + service["access_height"]/2),
    ]

    # ---- Mount：底面接触面（固定方式未知，不建孔） ----
    mount = [reference_face(p, L, W)]

    checks = [
        check_known("box_length", 76.2, L, source="components.json length（手稿）"),
        check_known("box_width", 41.0, W, source="components.json width（手稿）"),
        check_known("box_height", 20.3, H, source="components.json height（手稿，含电池）"),
        check_known("body_height_incl_cells", 20.3, body[0].BoundingBox().zlen,
                    source="components.json height（含电池，不含线/DC 头）"),
    ]

    return Component(
        id="P01",
        name="双 18650 电池盒（仅候选占位）",
        slug="dual_18650_holder",
        qty=1,
        candidate=True,
        kind="candidate",
        status="candidate_provisional_NOT_FOR_FABRICATION",
        local_frame={
            "origin": "盒体外廓中心，盒底 z=0",
            "axes": {
                "+X": "引线出线方向",
                "+Y": "盒体宽度方向",
                "+Z": "朝开放面",
            },
            "notes": "无 PCB；按底部包围盒中心取原点。电源方案未批准，禁止用于供电设计。",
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
                "id": "P01-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
                "note": "固定方式/安装耳未知，不建孔（A-P01-03）；电池方案由创作者决定",
            },
        ],
        connector_frames=[
            {
                "id": "P01-CF-01",
                "type": "dc_barrel_plug_assumed",
                "axis": "+X",
                "position_mm": [round(plug_center_x, 3), wire_y, round(H / 2, 3)],
                "note": "手稿“圆头线”仅物理接口线索；插头型号/极性/线长未测，不构成电气兼容",
            }
        ],
        assumption_ids=sorted(p.used_assumptions | {"A-P01-03"}),
        source_paths=[
            "hardware/components.json",
            "14_放大/14-01_尺寸图-按键-LED-电池盒.jpg",
            "12_双18650电池盒/12-01_电池盒-正面.jpg",
            "12_双18650电池盒/12-03_电池盒-带DC线.jpg",
            "12_双18650电池盒/12-04_电池盒-装电池俯视.jpg",
        ],
        checks=checks,
        pcb_bbox_mm=None,
        notes=(
            "仅几何候选占位：76.2×41×20.3（含电池）。0 装机 + 1 候选。线末插头随柔性引线单独摆放。"
            "不设计电池电路、不接线、不指导充电；供电/保护/充电由审核（O07）。"
        ),
        na_reasons={
            "Motion": "电池盒为静态件；上方取放属维修工况",
            "Service/normal": "正常运行无插拔/访问需求",
        },
    )
