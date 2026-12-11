"""Astra R1 可逆布置，正面左上为原点，mm，NOT FOR FABRICATION。"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Pose:
    model: str
    x: float
    y: float
    z: float
    angle: int = 0  # 绕整机 +Z，局部 +X 从右向下计角
    front: bool = True  # 先绕局部 X 转 180°，元件面朝外


@dataclass(frozen=True)
class Layout:
    size: tuple
    posts: float  # 四角内侧保守正方形占用，含紧固件预算
    poses: dict


def concept(code):
    # 坐标是布置变量，不代表安装孔或实物测量。
    size, post = {
        "A": ((242, 140, 49), 8),
        "B": ((254, 152, 52), 10),
        "C": ((226, 124, 42), 8),
        "D": ((258, 136, 48), 12),
    }[code]
    length, height, depth = size
    main, holder, expander = {
        "A": ((113, 55, 15, 0, False), (184, 53, 24, 90, False), (119, 114, 8, 0, False)),
        "B": ((122, 54, 19, 0, False), (193, 58, 25, 90, False), (121, 121, 9, 0, False)),
        "C": ((111, 44, 27, 90, True), (110, 89, 15, 0, False), (76, 111, 8, 0, False)),
        "D": ((90, 52, 15, 0, False), (177, 79, 17, 180, False), (112, 117, 9, 0, False)),
    }[code]
    poses = {
        "D01": Pose("D01", length/2, height/2, 6.8),
        "L01": Pose("L01", 44, 16, 15, 180),
        "A01": Pose("A01", length-31, 16, 12.5, 180),
        "J-L": Pose("J", 26 if code=="A" else 33, 46.5 if code=="B" else 48, 18, 0),
        "J-R": Pose("J", length-34, height-(28 if code=="B" else 33), 19.5, 180),
        "M": Pose("M01_M02", *main),
        "P01": Pose("P01", *holder),
        "E01": Pose("E01", *expander),
    }
    # 局部 +X 指向针脚。编号依次对应每组四个板中心。
    if code in ("A", "C"):
        left = [(17, height-59), (41, height-46), (17, height-31), (41, height-18)]
        right = [(length-17, 38), (length-41, 51), (length-17, 66), (length-41, 79)]
        directions = (0, 180)
    elif code == "B":
        left = [(22, 76), (45, 76), (22, 112), (45, 112)]
        right = [(length-45, 38), (length-22, 38), (length-45, 75), (length-22, 75)]
        directions = (90, 90)
    else:
        left = [(23+i*15, height-54+i*10) for i in range(4)]
        right = [(length-23-i*15, 35+i*10) for i in range(4)]
        directions = (90, 270)
    for side, points, direction in zip(("L", "R"), (left, right), directions):
        for i, (x, y) in enumerate(points, 1):
            poses[f"K-{side}{i}"] = Pose("K", x, y, 11.5, direction)
    return Layout(size, post, poses)
