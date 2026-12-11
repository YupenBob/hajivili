"""R1 概念间隙核算，NOT FOR FABRICATION。读取 Sol STEP，所有输出均为 mm。"""
import argparse
import hashlib
import itertools
import json
from dataclasses import replace
from pathlib import Path

import cadquery as cq
import numpy as np

from layout import concept

HERE = Path(__file__).resolve().parent
MODELS = HERE.parents[1] / "models"
NORMAL = ("Body", "Connector", "Mount", "Support", "Cable", "Motion", "Normal")
FIXED = ("Body", "Connector", "Mount", "Support")


def load_sol():
    manifest = json.loads((MODELS / "manifest.json").read_text())
    assert manifest["units"] == "mm" and not manifest["partial"]
    for key, path in (("components", MODELS.parent), ("assumptions", MODELS)):
        digest = hashlib.sha256((path / f"{key}.json").read_bytes()).hexdigest()
        assert digest == manifest["data_fingerprint"][key + "_json_sha256"]
    models = {}
    for item in manifest["components"]:
        if item["id"] in ("M01", "M02"):
            continue
        env = item["envelopes"].copy()
        service = env.pop("Service")
        env.update(Normal=service["normal"], Service=service["maintenance"])
        boxes = {}
        for role, info in env.items():
            if "path" not in info:
                continue
            solids = cq.importers.importStep(str(MODELS / info["path"])).solids().vals()
            assert len(solids) == info["solid_count"]
            bounds = [solid.BoundingBox() for solid in solids]
            arr = np.array([[[b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]] for b in bounds])
            for idx, func, key in ((0, np.min, "min"), (1, np.max, "max")):
                assert np.allclose(func(arr[:, idx], axis=0), info["bbox_mm"][key], atol=0.01, rtol=0)
            boxes[role] = np.round(arr, 5)
        models[item["id"]] = boxes
    return models


def placed(pose, boxes):
    if pose.angle % 90:
        raise ValueError("本轮位姿只支持 90° 的整数倍，任意角度需变换包围盒的八个顶点")
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][(pose.angle // 90) % 4]
    f = -1 if pose.front else 1
    rotation = np.array([[c, -s*f, 0], [s, c*f, 0], [0, 0, f]])
    assert round(np.linalg.det(rotation)) == 1
    ends = boxes @ rotation.T + [pose.x, pose.y, pose.z]
    return np.sort(ends, axis=1)


def pack(roles, names):
    arrays, tags = [], []
    for role in names:
        if role in roles:
            arrays.append(roles[role])
            tags.extend(f"{role}.{i+1}" for i in range(len(roles[role])))
    return np.concatenate(arrays), tags


def closest(a, b):
    aa, atags = a
    bb, btags = b
    sep = np.maximum(bb[None, :, 0] - aa[:, None, 1], aa[:, None, 0] - bb[None, :, 1])
    gaps = sep.max(axis=2)
    i, j = np.unravel_index(gaps.argmin(), gaps.shape)
    return (round(float(gaps[i, j]), 4), atags[i], btags[j], *np.round(sep[i, j], 4))


def support(pose, model):
    # 木托/紧固件的预留块。只预算区域，原孔位置仍为 null。
    width, height = model["Mount"][0, 1, :2] - model["Mount"][0, 0, :2]
    if pose.model == "K":
        blocks = [[[-width/2, -height/2, -4], [width/2, height/2, -2]],
                  [[-1.5, -4, -2], [1.5, 4, 0]]]
    elif pose.model in ("D01", "J"):
        blocks = []
        for sx, sy in itertools.product((-1, 1), repeat=2):
            x, y = sx*(width/2-3), sy*(height/2-3)
            blocks.append([[x-2, y-2, -4], [x+2, y+2, 0]])
    else:
        blocks = [[[-width/2, -height/2, -2], [width/2, height/2, 0]]]
    return placed(pose, np.array(blocks))


def trunk(layout):
    # 可从开背解除的三段 U 形汇线区；只核这部分路径和插头局部包络。
    l, h, t = layout.size
    z = t-13
    edge = layout.posts + 4
    blocks = [[[edge, 21, z], [edge+4, h-10, z+4]],
              [[edge, h-14, z], [l-edge, h-10, z+4]],
              [[l-edge-4, 21, z], [l-edge, h-10, z+4]]]
    return np.array(blocks), ["左线道", "底线道", "右线道"]


def shell(layout):
    l, h, t = layout.size
    w = 2
    boxes = {}
    def add(name, x0, y0, z0, x1, y1, z1):
        boxes[name] = (np.array([[[x0, y0, z0], [x1, y1, z1]]]), [name])
    add("左壁", 0, 0, 0, w, h, t)
    add("右壁", l-w, 0, 0, l, h, t)
    add("上壁", 0, 0, 0, l, w, t)
    add("下壁", 0, h-w, 0, l, h, t)
    add("背板", 0, 0, t-w, l, h, t)
    p = layout.posts
    for i, x in enumerate((w, l-w-p)):
        for j, y in enumerate((w, h-w-p)):
            add(f"角柱{i}{j}", x, y, w, x+p, y+p, t-w)
    return boxes


def front_check(name, roles):
    # 前板未知孔，以投影禁占区作条件检查。只放行运动件、光/声/显示通道。
    available = []
    for role in ("Motion", "Normal"):
        if role in roles and name != "M":
            available.extend(b for b in roles[role] if b[0, 2] < 2 and b[1, 2] > 0)
    rows = []
    for box, tag in zip(*pack(roles, NORMAL)):
        if box[0, 2] >= 2 or box[1, 2] <= 0:
            continue
        allowed = any(np.all(b[0, :2] <= box[0, :2]+1e-4) and
                      np.all(b[1, :2] >= box[1, :2]-1e-4) for b in available)
        rows.append((tag, allowed))
    return rows


def removal_order(code):
    # 后层先出。顺针方向受邻键阻挡的前排最后处理。
    keys = ["K-"+s+str(i) for s in "LR" for i in ((3, 4, 1, 2) if code=="B" else (2, 4, 1, 3))]
    return ["P01", "E01", "M", "J-L", "J-R", "D01", *keys, "L01", "A01"]


def analyse(code, models, aa_offset=(0.0, 0.0), with_holder=True):
    layout = concept(code)
    # 实测偏置按屏 PCB 局部 XY 表达。屏朝前，局部 Y 与整机 Y 反向。
    # PCB 及接插件随板移；只有光学窗口保持在整机中心。
    dx, dy = aa_offset
    screen = layout.poses["D01"]
    poses = dict(layout.poses, D01=replace(screen, x=screen.x-dx, y=screen.y+dy))
    if not with_holder:
        del poses["P01"]
    layout = replace(layout, poses=poses)
    roles = {name: {r: placed(p, arr) for r, arr in models[p.model].items()}
             for name, p in layout.poses.items()}
    roles["D01"]["Normal"] += np.array([dx, -dy, 0.0])
    for name, pose in layout.poses.items():
        roles[name]["Support"] = support(pose, models[pose.model])
    normal = {name: pack(parts, NORMAL) for name, parts in roles.items()}
    fixed = {name: pack(parts, FIXED) for name, parts in roles.items()}
    walls = shell(layout)
    records = []
    def record(mode, a, b, left, right):
        records.append((mode, a, b, *closest(left, right)))
    for a, parts in roles.items():
        record("自身托架", a, a, pack(parts, ["Support"]), pack(parts, ("Body", "Connector", "Cable", "Motion", "Normal")))
        record("汇线", a, "U", normal[a], trunk(layout))
    for b, geometry in walls.items():
        record("汇线", "U", b, trunk(layout), geometry)
    # Sol R1 m01_m02.build：三个底板端口后是 M01 的天线禁区。
    keepout = roles["M"]["Normal"]
    assert len(keepout) == 4
    antenna = (keepout[3:4], ["Normal.4"])
    for b, geometry in (normal | walls | {"U": trunk(layout)}).items():
        if b != "M":
            record("天线", "M", b, antenna, geometry)
    for a, b in itertools.combinations(roles, 2):
        record("固定", a, b, fixed[a], fixed[b])
        record("运行", a, b, normal[a], normal[b])
    for a, parts in roles.items():
        for b, geometry in walls.items():
            record("壳体", a, b, normal[a], geometry)
        if "Motion" in parts or a == "M":
            kind = "Normal" if a == "M" else "Motion"
            for b, geometry in (normal | walls).items():
                if a != b:
                    record("服务禁区" if a=="M" else "扫掠", a, b, pack(parts, [kind]), geometry)
    order = [name for name in removal_order(code) if name in roles]
    assert set(order) == set(roles) and len(order) == len(roles)
    for i, a in enumerate(order):
        remaining = {b: normal[b] for b in order[i+1:]}
        obstacles = remaining | {b: v for b, v in walls.items() if b != "背板"}
        if a == "M":
            # 组合源将 M01 的 USB、拔板、两键操作空间按此顺序附在 M02 之后。
            service = roles[a]["Service"]
            assert len(service) == 13
            for label, indices in (("编程USB", [8]), ("BOOT/EN", [10, 11])):
                corridor = (service[indices], [f"Service.{j+1}" for j in indices])
                for b, geometry in obstacles.items():
                    record(label, a, b, corridor, geometry)
        material, tags = pack(roles[a], ("Body", "Connector", "Support"))
        sweep = material.copy()
        sweep[:, 1, 2] += layout.size[2] - sweep[:, 0, 2].min()
        for b, geometry in obstacles.items():
            record("拔插", a, b, pack(roles[a], ["Service"]), geometry)
            record("后抽", a, b, (sweep, tags), geometry)
    return layout, roles, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", action="store_true", help="输出所有对和限界实体编号")
    parser.add_argument("--bounds", action="store_true", help="输出每个世界坐标盒的两端")
    parser.add_argument("--aa-offset", type=float, nargs=2, default=(0.0, 0.0),
                        metavar=("DX", "DY"), help="AA 相对 PCB 中心的局部偏置，mm")
    parser.add_argument("--without-holder", action="store_true", help="移除全部 P01 占位")
    args = parser.parse_args()
    if not (abs(args.aa_offset[0]) <= 12.26 and abs(args.aa_offset[1]) <= 3.03):
        parser.error("此敏感性仅适用 S04 当前 PCB 与 AA 尺寸内的偏移")
    models = load_sol()
    print("# NOT FOR FABRICATION | mm | Sol STEP 分实体 AABB")
    print("# 局部 AA 偏置", *args.aa_offset, "| P01", "移除" if args.without_holder else "保留")
    for code in "ABCD":
        layout, roles, rows = analyse(code, models, args.aa_offset, not args.without_holder)
        print(f"# {code} {layout.size}")
        if args.bounds:
            for a, parts in roles.items():
                for r, boxes in parts.items():
                    for i, box in enumerate(boxes, 1):
                        print(code, a, f"{r}.{i}", *box.flatten(), sep="\t")
        if args.pairs:
            print("方案 工况 实例1 实例2 g 包络1 包络2 sx sy sz".replace(" ", "\t"))
            for row in rows:
                print(code, *row, sep="\t")
        for mode in dict.fromkeys(row[0] for row in rows):
            subset = [r for r in rows if r[0]==mode]
            worst = min(subset, key=lambda r:r[3])
            print("#", mode, len(subset), "g<0", sum(r[3]<0 for r in subset), "g<2", sum(r[3]<2 for r in subset), "min", *worst[1:6])
        front = [(a, tag) for a, parts in roles.items() for tag, ok in front_check(a, parts) if not ok]
        print("# 前面板未归入功能窗口的穿越", front)


if __name__ == "__main__":
    main()
