"""R1 台账指标。尺寸为 mm，质量为 g；低可信度概念预算，NOT FOR FABRICATION。"""
import json
import math
from pathlib import Path

from layout import concept


# 用于比较位置的称重前情景（小值、代表值、大值）；不写回元件库。
MASS = {
    "D01": (30, 45, 60), "M": (25, 35, 45), "E01": (4, 6, 8),
    "L01": (3, 5, 7), "A01": (2, 3, 4), "J": (8, 12, 16), "K": (2, 3, 4),
}


def material(layout, active_area):
    length, height, depth = layout.size
    core = depth - 4
    # 2 mm 面积当量；外壳按矩形名义材料计，前板仅扣除标称 AA。
    panels = 2 * length * height - active_area
    walls = 2 * (length + height - 4) * core
    posts = 4 * layout.posts ** 2 * core / 2
    return panels + walls + posts, math.ceil(core / 2)


def mass_case(layout, area, model_tops, case, ballast):
    length, height, depth = layout.size
    centre = (length / 2, height / 2, depth / 2)
    density = (0.35, 0.50, 0.65)[case]  # g/cm³
    wood = (area + (2000, 4000, 6000)[case]) * 2 * density / 1000
    masses = [(wood, centre), ((10, 18, 26)[case], centre)]
    for name, pose in layout.poses.items():
        # 实际质心未知；以 PCB 底面到名义本体顶的中面近似。
        z = pose.z + (-1 if pose.front else 1) * model_tops[pose.model] / 2
        mass = ballast if name == "P01" else MASS[name.split("-")[0]][case]
        masses.append((mass, (pose.x, pose.y, z)))
    total = sum(m for m, _ in masses)
    cg = [sum(m * xyz[i] for m, xyz in masses) / total for i in range(3)]
    return total, tuple(round(x, 1) for x in cg)


if __name__ == "__main__":
    hardware = Path(__file__).resolve().parents[2]
    components = json.loads((hardware / "components.json").read_text())["components"]
    screen = next(c["dims"] for c in components if c["id"] == "D01")
    active_area = screen["active_width"]["value"] * screen["active_height"]["value"]
    manifest = json.loads((hardware / "models" / "manifest.json").read_text())
    model_tops = {c["id"]: c["bbox_mm"]["max"][2] for c in manifest["components"]}
    print("NOT FOR FABRICATION | 面积 mm²；质量 g；整机正面坐标 mm")
    for code in "ABCD":
        layout = concept(code)
        length, height, _ = layout.size
        area, layers = material(layout, active_area)
        side = (length - screen["length"]["value"]) / 2
        band = (height - screen["width"]["value"]) / 2
        grip = (side - layout.posts - 2, height - 2 * (layout.posts + 2))
        fraction = 100 * active_area / (length * height)
        print(code, layout.size, f"屏占比 {fraction:.2f}%，侧/上下 {side:.2f}/{band:.2f}，"
              f"单侧握持投影 {grip[0]:.2f}×{grip[1]:.0f}，名义用板 {area + 4000:.0f}，角柱等效层数 {layers}")
        for ballast in (0, 100):
            scenarios = [mass_case(layout, area, model_tops, case, ballast) for case in range(3)]
            print(f"  占位配重 {ballast}，质量小/中/大 "
                  + "/".join(f"{total:.0f}" for total, _ in scenarios)
                  + f"，中值质心 {scenarios[1][1]}")
