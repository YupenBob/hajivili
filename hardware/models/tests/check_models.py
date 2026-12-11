#!/usr/bin/env python3
"""从 STEP 独立回读元件、包络及实例（单位 mm）。"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import cadquery as cq

DEFAULT_BASE = Path(__file__).resolve().parents[1]
REPO_ROOT = DEFAULT_BASE.parents[1]
COMPONENTS_PATH = REPO_ROOT / "hardware" / "components.json"
ASSUMPTIONS_PATH = DEFAULT_BASE / "assumptions.json"
BBOX_TOL = .01
MARK = b"provisional / NOT FOR FABRICATION"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def bounds(shape):
    bb = shape.BoundingBox()
    return {"min": [bb.xmin, bb.ymin, bb.zmin], "max": [bb.xmax, bb.ymax, bb.zmax],
            "size": [bb.xlen, bb.ylen, bb.zlen]}


def solid_signature(shape):
    """每个实体的边界、质心、体积和拓扑计数。"""
    box = bounds(shape)
    return tuple(round(x, 4) for x in (*box["min"], *box["max"], *shape.Center().toTuple(),
                                      shape.Volume(), shape.Area())) + (
        len(shape.Faces()), len(shape.Edges()), len(shape.Vertices()))


def step_paths(entry):
    yield entry["body_step"]
    yield entry["material_step"]
    for kind, info in entry["envelopes"].items():
        scopes = info.values() if kind == "Service" else (info,)
        for scope in scopes:
            if "path" in scope:
                yield scope["path"]
    if entry.get("instances"):
        yield entry["instances"]["step"]


def same_bounds(actual, expected):
    return all(abs(a-b) <= BBOX_TOL for key in ("min", "max", "size")
               for a, b in zip(actual[key], expected[key], strict=True))


class Audit:
    def __init__(self, base):
        self.base = base
        self.shapes = {}
        self.passed = 0
        self.errors = []

    def check(self, condition, label):
        if condition:
            self.passed += 1
            print(f"[ok] {label}")
        else:
            self.errors.append(label)
            print(f"[FAIL] {label}")

    def read(self, relative):
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"非法 STEP 相对路径 {relative}")
        if relative not in self.shapes:
            with (self.base / path).open("rb") as raw:
                self.check(MARK in raw.read(256), f"{relative} 加工状态标签")
            shape = cq.importers.importStep(str(self.base / path)).val()
            solids = shape.Solids()
            self.check(solids and all(s.isValid() and s.Volume() > 0 and s.Shells()
                                      and all(sh.Closed() for sh in s.Shells()) for s in solids),
                       f"{relative} {len(solids)} 个有效、闭合且正体积的实体")
            self.shapes[relative] = shape
        return self.shapes[relative]

    def close(self, actual, expected, label):
        self.check(abs(actual - expected) <= BBOX_TOL, label)

    def compare(self, actual, expected, label):
        self.check(Counter(map(solid_signature, actual.Solids())) ==
                   Counter(map(solid_signature, expected.Solids())), label)


def check_envelopes(audit, entry):
    cid = entry["id"]
    env = entry["envelopes"]
    audit.check(set(env) == {"Body", "Connector", "Cable", "Motion", "Service", "Mount"},
                f"{cid} 六类包络")
    audit.check(set(env["Service"]) == {"normal", "maintenance"}, f"{cid} 两个 Service 工况")
    for kind, desc in env.items():
        scopes = desc.items() if kind == "Service" else [(kind, desc)]
        for label, info in scopes:
            if "not_applicable" in info:
                audit.check(info["not_applicable"] and "path" not in info, f"{cid} {label} 标记原因")
                continue
            shape = audit.read(info["path"])
            audit.check(same_bounds(bounds(shape), info["bbox_mm"]) and
                        len(shape.Solids()) == info["solid_count"] and
                        abs(sum(s.Volume() for s in shape.Solids())-info["total_solid_volume_mm3"]) <= .001,
                        f"{cid} {label} 包络边界、实体数和体积")
    body = audit.read(entry["body_step"])
    connector = audit.read(env["Connector"]["path"])
    material = audit.read(entry["material_step"])
    audit.compare(body, audit.read(env["Body"]["path"]), f"{cid} Body-only 与 Body 包络一致")
    audit.compare(material, cq.Compound.makeCompound(body.Solids() + connector.Solids()),
                  f"{cid} 材料文件逐实体对应 Body + Connector")
    for key, stats_key, shape in (("bbox_mm", "geometry_stats", body),
                                  ("material_bbox_mm", "material_geometry_stats", material)):
        audit.check(same_bounds(bounds(shape), entry[key]), f"{cid} {key} ±{BBOX_TOL} mm")
        audit.check(len(shape.Solids()) == entry[stats_key]["solid_count"] and
                    abs(sum(s.Volume() for s in shape.Solids())-entry[stats_key]["total_solid_volume_mm3"]) <= .001,
                    f"{cid} {stats_key} 实体数和体积")
    return body, connector, material


def check_dimensions(audit, entry, authoritative, body, connector):
    cid = entry["id"]
    dims = entry["source_dims"]
    audit.check(authoritative["dims"] == dims and entry["source_pins"] == authoritative.get("pins"),
                f"{cid} 尺寸来源、基准、状态及原始未知值")

    def dim(key):
        return dims.get(key, {}).get("value")

    pcb = body.Solids()[0]
    bb = bounds(pcb)
    for key, idx in (("length", 0), ("width", 1), ("pcb", 2)):
        if key in dims and dim(key) is not None:
            audit.close(bb["size"][idx], dim(key), f"{cid} STEP 主外廓 {key}={dim(key)}")
    if cid != "P01":
        audit.check(same_bounds(bb, {"min": [-bb["size"][0]/2, -bb["size"][1]/2, 0],
                                    "max": [bb["size"][0]/2, bb["size"][1]/2, bb["size"][2]],
                                    "size": entry["pcb_bbox_mm"]["size"]}), f"{cid} PCB 局部基准")
    for key, solid_idx, axis in {
        "J": [("skirt_diameter", 2, 0)],
        "K": [("lower_structure_width", 1, 1), ("stem_width", 2, 0),
              ("cap_diameter", 3, 0), ("cap_height", 3, 2)],
        "L01": [("led_base_diameter", 1, 0), ("led_body_diameter", 2, 0)],
    }.get(cid, []):
        audit.close(bounds(body.Solids()[solid_idx])["size"][axis], dim(key), f"{cid} STEP {key}")
    if dim("height") is not None:
        audit.close(bounds(body)["max"][2], dim("height"), f"{cid} 从 z=0 到主体峰值")
    if cid == "L01":
        # 俯视板轮廓在灯区和连接端变宽，中间窄颈。测轮廓阶跃边位置。
        vertices = [v.toTuple() for v in pcb.Vertices()]
        xs = sorted({round(x, 4) for x, _, _ in vertices})
        audit.close(xs[1]-xs[0], dim("end_tab_length"), "L01 连接端沿 X 长度")
        audit.close(xs[-1]-xs[-2], dim("light_region_length"), "L01 灯区沿 X 长度")
        end_y = [y for x, y, _ in vertices if abs(x-xs[-1]) < BBOX_TOL]
        audit.close(max(end_y)-min(end_y), dim("light_region_width"), "L01 灯条横宽")
        mount = audit.read(entry["envelopes"]["Mount"]["path"])
        audit.close(mount.Volume() / bounds(mount)["size"][2], pcb.Volume()/dim("pcb"), "L01 Mount 与实际异形板对应")
    if cid == "D01":
        view = audit.read(entry["envelopes"]["Service"]["normal"]["path"])
        audit.close(bounds(view)["size"][0], dim("active_width"), "D01 AA 宽")
        audit.close(bounds(view)["size"][1], dim("active_height"), "D01 AA 高")
        audit.check(entry["active_area"]["known_offset_mm"] is None, "D01 权威 AA 偏移保留 null")
        audit.close(bounds(connector)["max"][2], 0, "D01 背面连接器贴合 PCB 底面")
    if cid in {"M02", "J", "L01", "A01", "D01", "E01"}:
        audit.check(any(m["type"] == "mounting_holes" and m["positions_mm"] is None
                        for m in entry["mounting_interfaces"]), f"{cid} 未知孔位无加工坐标")


def check_motion(audit, entry, body):
    cid = entry["id"]
    motion = audit.read(entry["envelopes"]["Motion"]["path"])
    spec = entry["motion_parameters"]
    if cid == "K":
        for source, cover in zip(body.Solids()[3:1:-1], motion.Solids(), strict=True):
            press = spec["travel_mm"]["range"][1]
            for offset in (0, -press/2, -press):
                audit.check(source.translate((0, 0, offset)).cut(cover).Volume() < 1e-6,
                            f"K 帽/杆在 z 偏移 {offset} 时包含于扫掠")
        audit.check(bounds(body)["min"][2] < 0, "K 焊点进入材料占位")
        adhesive = audit.read(entry["envelopes"]["Mount"]["path"]).Solids()[1]
        audit.check(all(s.intersect(adhesive).Volume() < 1e-6 for s in body.Solids()[4:]),
                    "K 胶区避开焊点投影")
    else:
        max_angle = spec["deflection_deg"]["range"][1]
        max_press = spec["press_travel_mm"]["range"][1]
        pivot = cq.Vector(*spec["pivot_local_mm"])
        for source, cover in zip(body.Solids()[2:5], motion.Solids(), strict=True):
            for angle, azimuth, press in [(0, 0, 0), (max_angle*.37, 68, max_press/2),
                                          (max_angle, 145, max_press)]:
                rad = math.radians(azimuth)
                displaced = source.rotate(pivot, pivot + cq.Vector(math.cos(rad), math.sin(rad), 0), angle)
                displaced = displaced.translate((0, 0, -press))
                audit.check(displaced.cut(cover).Volume() < 1e-6,
                            f"J 裙/杆/帽抽查：{angle:g}° 倾转、{azimuth}° 方位、{press:g} 下压")


def check_instances(audit, entry, material):
    cid = entry["id"]
    spec = entry["instances"]
    audit.check(spec["count"] == len(spec["placements"]) == entry["qty"], f"{cid} 实例数量")
    moved, boxes = [], []
    for p in spec["placements"]:
        shape = material.rotate((0, 0, 0), (0, 0, 1), p["rotation_z_deg"]).translate(p["translation_mm"])
        moved.extend(shape.Solids())
        boxes.append(bounds(shape))
    inst = audit.read(spec["step"])
    audit.compare(inst, cq.Compound.makeCompound(moved), f"{cid} STEP 实例与逐一刚体变换一致")
    audit.check(same_bounds(bounds(inst), spec["bbox_mm"]), f"{cid} 实例外廓与 manifest 一致")
    audit.check(all(any(a["max"][i] <= b["min"][i] or b["max"][i] <= a["min"][i] for i in range(3))
                    for j, a in enumerate(boxes) for b in boxes[j+1:]), f"{cid} 示例实例彼此分开")


def check_assembly(audit, entries):
    asm, dev, base = (entries[key] for key in ("M01_M02", "M01", "M02"))
    mating = next(m for m in asm["mounting_interfaces"] if m["type"] == "m01_m02_mating")
    offset = mating["m01_translation_mm"]
    upper = audit.read(dev["material_step"]).translate(offset)
    lower = audit.read(base["material_step"])
    audit.compare(audit.read(asm["material_step"]), cq.Compound.makeCompound(lower.Solids()+upper.Solids()),
                  "M01_M02 组合 STEP 与两单件材料平移拼合一致")
    records = {c["name"]: c for c in asm["interface_checks"]}
    audit.check(set(records) == {"pin_rows_aligned", "insertion_depth_and_housing_seating",
                                 "only_paired_pin_socket_overlap", "lift_clear_of_base_above_seating_plane",
                                 "vertical_cable_clear_of_material", "antenna_keepout_clear_of_base_material"}
                and all(c["status"] == "pass" for c in records.values()), "M01_M02 六项接口、走线及天线记录")
    audit.check(all(d > 0 for d in mating["insertion_depth_mm"])
                and records["only_paired_pin_socket_overlap"]["overlap_pairs"] == records["pin_rows_aligned"]["pins"],
                "M01_M02 仅各针与对应母座块有正体积交集")
    usb = next(f for f in dev["connector_frames"] if f["type"] == "micro_usb_receptacle")
    combined_usb = next(f for f in asm["connector_frames"] if f["owner"] == "M01")
    audit.check(all(abs(a+b-c) < BBOX_TOL for a, b, c in zip(usb["position_mm"], offset, combined_usb["position_mm"])),
                "M01_M02 主控 USB 端口位置使用实际刚体变换")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE)
    args = parser.parse_args()
    manifest = load_json(args.manifest or args.base / "manifest.json")
    authoritative = {c["id"]: c for c in load_json(COMPONENTS_PATH)["components"]}
    assumptions_list = load_json(ASSUMPTIONS_PATH)["assumptions"]
    assumptions = {a["id"]: a for a in assumptions_list}
    audit = Audit(args.base)
    entries = {e["id"]: e for e in manifest["components"]}
    audit.check(manifest["units"] == "mm" and len(entries) == len(manifest["components"]), "单位与唯一元件 ID")
    audit.check(entries.keys() <= authoritative.keys() | {"M01_M02"}, "元件 ID 在任务范围")
    if not manifest["partial"]:
        audit.check(entries.keys() == authoritative.keys() | {"M01_M02"}, "9 类元件及组合完整")
    for key, path in (("components_json_sha256", COMPONENTS_PATH), ("assumptions_json_sha256", ASSUMPTIONS_PATH)):
        audit.check(hashlib.sha256(path.read_bytes()).hexdigest() == manifest["data_fingerprint"][key], key)
    audit.check(len(assumptions) == len(assumptions_list) and all(
        all(a.get(key) for key in ("field", "basis", "impact", "backfill", "confidence", "status", "source_paths"))
        and all((REPO_ROOT/p).is_file() for p in a["source_paths"]) for a in assumptions_list
    ), "假设具备唯一 ID、来源、基准、影响、可信度与回填方法")
    for cid, entry in entries.items():
        audit.check("NOT_FOR_FABRICATION" in entry["status"]
                    and entry["validation_status"] == "model_level_pass_not_physical_validation", f"{cid} 状态")
        audit.check(entry["source_paths"] and all(not Path(p).is_absolute() and (args.base/p).is_file()
                                                for p in entry["source_paths"]), f"{cid} 相对来源路径")
        allowed = {cid, "GLOBAL"}
        if cid == "M01_M02":
            allowed.update(("M01", "M02"))
        if cid == "M02":
            allowed.add("M01")  # 两板用同一对插针列
        audit.check(set(entry["assumption_ids"]) <= assumptions.keys()
                    and all(assumptions[a]["component"] in allowed for a in entry["assumption_ids"]
                            if a in assumptions), f"{cid} 假设引用及归属")
        body, connector, material = check_envelopes(audit, entry)
        if cid in authoritative:
            check_dimensions(audit, entry, authoritative[cid], body, connector)
        if cid in {"J", "K"}:
            check_motion(audit, entry, body)
            check_instances(audit, entry, material)
        if preview := entry["preview"]:
            path = args.base / preview
            with path.open("rb") as stl:
                header = stl.read(84)
            tris = struct.unpack("<I", header[80:])[0]
            audit.check(not Path(preview).is_absolute() and MARK in header[:80]
                        and tris > 0 and path.stat().st_size == 84 + tris*50, f"{cid} 预览 STL")
    if {"M01_M02", "M01", "M02"} <= entries.keys():
        check_assembly(audit, entries)
    if not manifest["partial"]:
        used = {a for e in entries.values() for a in e["assumption_ids"]}
        audit.check(used == assumptions.keys(), "整库假设均被引用")
        expected = {p for entry in entries.values() for p in step_paths(entry)}
        actual = {p.relative_to(args.base).as_posix() for folder in ("step", "envelopes")
                  for p in (args.base/folder).glob("*.step")}
        audit.check(actual == expected, f"磁盘与 manifest 的 {len(expected)} 个 STEP 路径一致")
    print(f"结果: {audit.passed} 项通过, {len(audit.errors)} 失败")
    return bool(audit.errors)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"[FAIL] 读入或结构校验失败：{error}")
