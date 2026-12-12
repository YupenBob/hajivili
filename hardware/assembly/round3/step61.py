"""T61 • 机械装配与独立安装位 STEP，mm • NOT FOR FABRICATION"""

from core import H, MARK, OUT, T57, W, dump, height, p, read
import cadquery as cq
from assembly61 import Project
from collections import defaultdict


def save(path, assembly):
    assembly.export(str(path), write_pcurves=False)
    data = path.read_bytes().replace(
        b"HEADER;", b"HEADER;\n/* HajiVILI-H1 R3 - mm - NOT FOR FABRICATION */", 1
    )
    path.write_bytes(b"\n".join(line.rstrip() for line in data.splitlines()) + b"\n")


def export(model):
    directory = OUT / "step"
    directory.mkdir(exist_ok=True)
    full = cq.Assembly(name="HajiVILI-H1 R3 " + MARK)
    index = {}
    grouped = defaultdict(list)
    for q in model.live:
        grouped[q.owner].append(q)
    for name, parts in grouped.items():
        sub = cq.Assembly(name=name)
        for q in parts:
            sub.add(
                q.solid,
                name=q.tag.replace("/", "_"),
                color=cq.Color(*(v / 255 for v in bytes.fromhex(q.color[1:]))),
            )
        full.add(sub)
        save(directory / (name + ".step"), sub)
        index[name] = dict(
            group=model.groups[name],
            solids=len(parts),
            volume=sum(q.solid.Volume() for q in parts),
            tags=[q.tag for q in parts],
        )
    save(OUT / "HajiVILI-H1-R3.step", full)
    dump(
        "assembly.json",
        base=read(T57 / "structure.json")["sha256"],
        origin="正面左上，X右 Y下 Z向背",
        outer=[W, H, height],
        poses=p.export(),
        pose_basis="T57 原位姿与基线 plan 仅用于比对。R3 板件以 wood 和 inputs.json 的参数为准。",
        parts=index,
        wood=[b.info() for b in model.boards.values()],
        fasteners=model.hardware,
        pads=model.contacts,
        paths=model.paths,
    )
    print("STEP", len(model.live), len(index), "wood", len(model.boards), flush=True)


if __name__ == "__main__":
    export(Project())
