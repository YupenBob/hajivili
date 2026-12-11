"""以 M02 局部基准表达组合装配。只计算现有两板的模型接口。"""

import cadquery as cq

import m01
import m02
from common import Component, Params, bbox_dict, box, check_known, compound


def translated(solids, translation):
    return [solid.translate(cq.Vector(*translation)) for solid in solids]


def interference_pairs(upper, lower):
    """返回具有正体积交集的实体对（相切接触另行记录）。"""
    overlaps = set()
    for i, a in enumerate(upper):
        aa = a.BoundingBox()
        for j, b in enumerate(lower):
            bb = b.BoundingBox()
            if all(getattr(aa, f"{axis}min") < getattr(bb, f"{axis}max")
                   and getattr(bb, f"{axis}min") < getattr(aa, f"{axis}max") for axis in "xyz"):
                if a.intersect(b).Volume() > 1e-6:
                    overlaps.add((i, j))
    return overlaps


def build() -> Component:
    dev, base = m01.build(), m02.build()
    p1, p2 = Params("M01"), Params("M02")
    gap, base_t = p2.need("stack_gap"), p2.need("pcb")
    dx, dz = p2.assume("A-M02-03"), base_t + gap
    offset = (dx, 0, dz)
    upper_body = translated(dev.body, offset)
    upper_conn = translated(dev.connector, offset)
    upper_material = upper_body + upper_conn
    body = base.body + upper_body
    connector = base.connector + upper_conn

    pins = [f for f in dev.connector_frames if f["type"] == "male_pin_header"]
    sockets = [f for f in base.connector_frames if f["type"] == "m01_socket_row"]
    pin_count = sum(f["pins"] for f in pins)
    aligned = len(pins) == len(sockets) and all(
        a["pins"] == b["pins"] and a["pitch_mm"] == b["pitch_mm"]
        and abs(a["row_y_mm"] - b["row_y_mm"]) <= .01
        and all(abs(x + dx - y) <= .01 for x, y in zip(a["x_range_mm"], b["x_range_mm"]))
        for a, b in zip(pins, sockets)
    )
    depths = [b["socket_top_z_mm"] - (a["z_tip_mm"] + dz) for a, b in zip(pins, sockets)]
    housing_z = dz - p1.assume_raw("A-M01-09")["housing_depth_below"]
    insertion_ok = all(d > 0 and a["z_tip_mm"] + dz > base_t and housing_z >= b["socket_top_z_mm"] - .01
                       for a, b, d in zip(pins, sockets, depths))

    # 按两排各“针 + 针座”的导出顺序，只允许各针与对应母座的插入段相交。
    allowed = set()
    start = len(upper_body)
    for row_idx, row in enumerate(pins):
        allowed.update((start + i, len(base.body) + row_idx) for i in range(row["pins"]))
        start += row["pins"] + 1
    actual = interference_pairs(upper_material, base.material())
    # 上提时 M01 外廓跨过的空间。保留原上层材料，检查更高的底板障碍。
    low, high = bbox_dict(compound(upper_material))["min"], bbox_dict(compound(upper_material))["max"]
    lift = p2.assume_raw("A-M02-10")["lift"]
    lift_path = box(low[0], high[0], low[1], high[1], dz, high[2] + lift)
    unplug_blockers = interference_pairs([lift_path], base.material())
    cable_blockers = interference_pairs(base.cable, base.material() + upper_material)
    antenna_blockers = interference_pairs(translated(dev.service_normal, offset), base.material())

    gap_range = p2.assumption_range("A-M02-02")
    fixed_top = bbox_dict(compound(dev.material()))["max"][2]
    h_range = [round(base_t + value + fixed_top, 4) for value in gap_range]
    tall = bbox_dict(compound(body + connector))["max"][2]

    frames = [dict(frame, owner="M02") for frame in base.connector_frames]
    usb = next(f for f in dev.connector_frames if f["type"] == "micro_usb_receptacle")
    frames.append(dict(usb, owner="M01", position_mm=[x + y for x, y in zip(usb["position_mm"], offset)]))

    def finding(name, passed, **details):
        return dict(name=name, status="pass" if passed else "fail", **details)

    checks = [
        finding("pin_rows_aligned", aligned, pins=pin_count),
        finding("insertion_depth_and_housing_seating", insertion_ok,
                depth_mm=[round(d, 4) for d in depths]),
        finding("only_paired_pin_socket_overlap", aligned and actual == allowed,
                overlap_pairs=len(actual), unexpected=sorted(actual - allowed),
                missing=sorted(allowed - actual)),
        finding("lift_clear_of_base_above_seating_plane", not unplug_blockers,
                obstruction_pairs=sorted(unplug_blockers), lift_mm=lift),
        finding("vertical_cable_clear_of_material", not cable_blockers, obstruction_pairs=sorted(cable_blockers)),
        finding("antenna_keepout_clear_of_base_material", not antenna_blockers, obstruction_pairs=sorted(antenna_blockers)),
    ]
    return Component(
        id="M01_M02", name="M01+M02 组合装配占位", slug="assembly", qty=1, kind="assembly",
        local_frame={"origin": "M02 PCB 外廓中心、板底 z=0",
                     "axes": {"+X": "同 M02（DC/USB 端）", "+Y": "同 M02", "+Z": "朝 M01 元件面"}},
        body=body, connector=connector, cable=base.cable,
        service_normal=base.service_normal + translated(dev.service_normal, offset),
        service_maintenance=base.service_maintenance + translated(dev.service_maintenance, offset) + [lift_path],
        mount=base.mount,
        mounting_interfaces=base.mounting_interfaces + [
            {"type": "m01_m02_mating", "m01_translation_mm": list(offset),
             "insertion_depth_mm": [round(d, 4) for d in depths]}
        ],
        connector_frames=frames,
        interface_checks=checks,
        checks=[check_known("board_gap", gap, dz - base_t, source="components.json dims.stack_gap + A-M02-02")],
        assembly_sensitivity={
            "material_top_mm": tall, "board_gap_range_mm": gap_range,
            "material_top_range_mm_varying_gap_only": h_range,
            "assumption_ids": ["A-M02-02", "A-ASM-01"],
            "note": "固定 M01 其余名义几何，只变净距的高度预算。两端需重新核对针尾、母座和干涉。",
        },
        source_paths=sorted(set(dev.source_paths + base.source_paths)),
        assumption_ids=sorted(set(dev.assumption_ids + base.assumption_ids + ["A-ASM-01"])),
        notes="先固定底板，再从 +Z 插 M01；维修先移除阻挡该路径的线束。整机只取一套组合占位。",
        na_reasons={"Motion": "M01 插拔属于维修工况"},
    )
