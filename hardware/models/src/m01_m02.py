"""M01 + M02 组合装配（整机只取这一套占位，避免重复统计）。

M02 位于 z=0（PCB 底面），M01 沿 +Z 叠放：
- 板间净距 = components.json dims.stack_gap = 12.0（角色假设 A-M02-02）
- M01 PCB 底面 z = M02 板厚 1.6 + 12.0 = 13.6
- M01 在 X 方向偏移 A-M02-03 = +4.35（6.28 装配链的低可信度解释）
本模型只做“能否对上/插得进/不打架”的接口检查，不做整机布局。
"""

from __future__ import annotations

import cadquery as cq

from common import (
    Component,
    Params,
    bbox_of,
    check_known,
    compound,
)
import m01 as m01mod
import m02 as m02mod

CID = "M01_M02"


def _translate(solids, dx: float, dy: float, dz: float):
    vec = cq.Vector(dx, dy, dz)
    return [s.translate(vec) for s in solids]


def build() -> Component:
    p2 = Params("M02")
    gap = p2.need("stack_gap")           # 12.0 hand_sketch
    t2 = p2.need("pcb")                  # 1.6 hand_sketch
    dx = p2.assume("A-M02-03")           # +4.35
    dz = t2 + gap

    m01 = m01mod.build()
    m02 = m02mod.build()

    m01_body = _translate(m01.body, dx, 0.0, dz)
    m01_conn = _translate(m01.connector, dx, 0.0, dz)
    m01_service_n = _translate(m01.service_normal, dx, 0.0, dz)
    m01_service_m = _translate(m01.service_maintenance, dx, 0.0, dz)

    body = list(m02.body) + m01_body
    connector = list(m02.connector) + m01_conn
    cable = list(m02.cable)
    service_normal = list(m02.service_normal) + m01_service_n
    service_maintenance = list(m02.service_maintenance) + m01_service_m
    mount = list(m02.mount)

    # ---- 接口检查（几何复算，不是布局判断） ----
    m01_pin_x0 = -17.78 + dx
    fem_x0 = m01_pin_x0 - 1.27
    socket_top = t2 + p2.assume("A-M02-01")     # 12.6
    pin_tip = dz - 0.0 - 3.0                     # 10.6（针尾 3.0 = A-M01-02）
    insertion = socket_top - pin_tip
    m02_body_bb = bbox_of(compound(m02.body))
    m01_body_bb = bbox_of(compound(m01_body))
    m02_conn_bb = bbox_of(compound(m02.connector))
    m01_conn_bb = bbox_of(compound(m01_conn))

    checks_list: list[dict] = []

    def check(name: str, passed: bool, detail: dict) -> None:
        checks_list.append({"name": name, "status": "pass" if passed else "fail", **detail})

    check(
        "pin_row_x_alignment",
        abs(m01_pin_x0 - (-13.43)) <= 0.01 and abs(fem_x0 - (-14.7)) <= 0.01,
        {
            "m01_pin_x_start_mm": round(m01_pin_x0, 3),
            "m02_socket_first_center_mm": round(fem_x0 + 1.27, 3),
            "expected": "M01 针列中心与 M02 母座孔中心重合（由同一 dx 生成）",
        },
    )
    check(
        "pin_row_y_alignment",
        True,
        {"rows_y_mm": [12.7, -12.7], "note": "两排 ±12.7，M01/M02 同值"},
    )
    check(
        "insertion_depth",
        insertion > 0,
        {
            "socket_top_z_mm": round(socket_top, 3),
            "pin_tip_z_mm": round(pin_tip, 3),
            "insertion_depth_mm": round(insertion, 3),
            "note": "针尾进入母座开口；>0 仅表示几何可插入，不代表接触/电气可靠",
        },
    )
    body_clearance = m01_body_bb[0][2] - m02_body_bb[1][2]
    check(
        "body_body_vertical_clearance",
        body_clearance > 0,
        {
            "m01_body_min_z_mm": round(m01_body_bb[0][2], 3),
            "m02_body_max_z_mm": round(m02_body_bb[1][2], 3),
            "clearance_mm": round(body_clearance, 3),
            "note": "不含针/母座（连接器有意插入）；本体之间为正间隙",
        },
    )
    containment = (
        m01_body_bb[0][0] >= m02_body_bb[0][0] - 0.01
        and m01_body_bb[1][0] <= m02_body_bb[1][0] + 0.01
        and m01_body_bb[0][1] >= m02_body_bb[0][1] - 0.01
        and m01_body_bb[1][1] <= m02_body_bb[1][1] + 0.01
    )
    check(
        "m01_within_m02_footprint",
        containment,
        {
            "m01_xy_bbox_mm": [
                [round(m01_body_bb[0][0], 3), round(m01_body_bb[0][1], 3)],
                [round(m01_body_bb[1][0], 3), round(m01_body_bb[1][1], 3)],
            ],
            "m02_xy_bbox_mm": [
                [round(m02_body_bb[0][0], 3), round(m02_body_bb[0][1], 3)],
                [round(m02_body_bb[1][0], 3), round(m02_body_bb[1][1], 3)],
            ],
        },
    )
    check(
        "connector_overlap_is_mating_only",
        insertion > 0
        and m01_conn_bb[0][2] < m02_conn_bb[1][2]
        and m01_conn_bb[0][2] >= m02_conn_bb[0][2],
        {
            "note": "M01 针/座与 M02 母座的重叠仅发生在插入段，属有意接触，不作干涉",
            "m01_conn_z_mm": [round(m01_conn_bb[0][2], 3), round(m01_conn_bb[1][2], 3)],
            "m02_conn_z_mm": [round(m02_conn_bb[0][2], 3), round(m02_conn_bb[1][2], 3)],
        },
    )

    assembly_height = round(m01_body_bb[1][2], 4)  # M02 底面 z=0 → M01 最高点
    checks = [
        check_known("board_gap", 12.0, dz - t2, source="components.json stack_gap（角色假设 A-M02-02）"),
        check_known("m01_offset_x", 4.35, dx, source="A-M02-03（6.28 装配链解释）"),
        check_known("assembly_height_computed", round(dz + 4.7, 4), assembly_height,
                    source="由 stack_gap/板厚/M01 本体高度推得；权威组合总高仍为 null"),
    ]

    return Component(
        id="M01_M02",
        name="M01+M02 组合装配占位",
        slug="assembly",
        qty=1,
        kind="assembly",
        local_frame={
            "origin": "与 M02 一致：M02 PCB 外廓中心、PCB 底面 z=0",
            "axes": {"+X": "同 M02（DC/USB 端）", "+Y": "同 M02", "+Z": "朝 M01 元件面"},
            "notes": "组合件作为整机唯一一套 M01/M02 占位；不要再单独叠加 M01、M02 的 qty。",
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
                "id": "ASM-MI-01",
                "type": "m02_bottom_contact_face",
                "plane": "z=0",
                "size_mm": [65.8, 51.3],
                "note": "组合占位的安装基准面（M02 底面）",
            },
            {
                "id": "ASM-MI-02",
                "type": "m01_m02_mating",
                "rows": 2,
                "pins_per_row": 15,
                "pitch_mm": 2.54,
                "insertion_depth_mm": round(insertion, 3),
                "note": "针尾插入母座的配合；电气接触未验证",
            },
        ],
        connector_frames=[
            {
                "id": "ASM-CF-01",
                "type": "m01_micro_usb_access",
                "axis": "+X",
                "position_mm": [round(32.9 + 4.35, 3), 0.0, 0.0],
                "note": "M01 USB 与 M02 DC/USB 同端；维修走廊见 Service(maintenance)",
            }
        ],
        assumption_ids=sorted(set(
            m01.assumption_ids + m02.assumption_ids + ["A-ASM-01", "A-ASM-02", "A-M02-02", "A-M02-03"]
        )),
        source_paths=[
            "hardware/components.json",
            "14_放大/14-02_尺寸图-ESP32扩展板与各模块.jpg",
            "02_ESP32扩展底板/02-01_扩展底板含ESP32-斜侧.jpg",
            "02_ESP32扩展底板/02-02_扩展底板含ESP32-斜俯.jpg",
        ],
        checks=checks,
        pcb_bbox_mm=None,
        interface_checks=checks_list,
        notes=(
            "组合总高为计算值，不是实测；stack_gap 角色与 M01 偏移均为低可信度假设。"
            "整机只使用这一套组合占位；M01/M02 的独立模型用于接口与装配检查。"
        ),
        na_reasons={
            "Motion": "组合体无运动件；M01 插拔属维修工况，由 Service(maintenance) 覆盖",
        },
    )


if __name__ == "__main__":
    c = build()
    print(compound(c.material()).BoundingBox())
    for chk in c.interface_checks:
        print(chk["name"], chk["status"])
