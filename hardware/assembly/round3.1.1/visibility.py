"""从 R3 总装 STEP 检查整个尖标的接合投影及穿窗视线。NOT FOR FABRICATION。"""

import ctypes as ct
import subprocess
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import shapely as sh
from guides import HERE, R3, assembly, wood
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool


def triangles(shape):
    BRepMesh_IncrementalMesh(shape, 0.01, False, 0.12, False)
    faces = TopExp_Explorer(shape, TopAbs_FACE)
    result = []
    while faces.More():
        loc = TopLoc_Location()
        mesh = BRep_Tool.Triangulation_s(TopoDS.Face_s(faces.Current()), loc)
        transform = loc.Transformation()
        points = np.array(
            [mesh.Node(i).Transformed(transform).Coord() for i in range(1, mesh.NbNodes() + 1)]
        )
        indices = np.array([mesh.Triangle(i).Get() for i in range(1, mesh.NbTriangles() + 1)])
        result.append(points[indices - 1])
        faces.Next()
    return np.vstack(result)


def geometry():
    """按 XCAF 名称取实体，叠加一级组的安装变换。"""
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    if reader.ReadFile(str(R3 / "HajiVILI-H1-R3.step")) != IFSelect_RetDone or not reader.Transfer(
        doc
    ):
        raise ValueError("STEP")
    roots = TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    if roots.Length() != 1:
        raise ValueError("STEP roots")

    def children(parent):
        labels = TDF_LabelSequence()
        tool.GetComponents_s(parent, labels)
        for i in range(1, labels.Length() + 1):
            component, ref, name = labels.Value(i), TDF_Label(), TDataStd_Name()
            if not tool.GetReferredShape_s(component, ref) or not ref.FindAttribute(
                TDataStd_Name.GetID_s(), name
            ):
                raise ValueError("STEP label")
            yield name.Get().ToExtString(), ref, component

    expected = {s.replace("/", "_"): s for v in assembly["parts"].values() for s in v["tags"]}
    meshes = {}
    for owner, label, group in children(roots.Value(1)):
        placement = tool.GetLocation_s(group)
        for name, _, leaf in children(label):
            tag = expected.pop(name)
            if tag.split("/")[0] != owner:
                raise ValueError(tag)
            if (
                "/Cable." in tag
                or "/Route." in tag
                or (owner in ("J-L", "J-R") and "/Body." in tag and int(tag.split(".")[-1]) >= 3)
            ):
                continue
            meshes[tag] = triangles(tool.GetShape_s(leaf).Moved(placement))
    if expected:
        raise ValueError(expected)
    return meshes


def rays(meshes, points, normals, samples):
    """复用 T61 的双面三角网格 BVH。sight 不采纹理，场景构造仅读七张空白贴图。"""
    mesh = np.vstack(list(meshes.values()))
    data = np.zeros((len(mesh), 24), dtype="f")
    data[:, :9] = mesh.reshape(-1, 9)
    xyz, directions, targets = [
        np.ascontiguousarray(a, dtype="f") for a in (points, normals, samples)
    ]
    hits = np.zeros(len(points), dtype="i")
    candidates = sum(
        int(np.sum((targets[:, i] - p[i]) * n[i] > 0))
        for p, n in zip(xyz, directions)
        for i in range(3)
        if n[i]
    )
    with TemporaryDirectory(dir=HERE) as folder:
        lib = Path(folder) / "sight.so"
        maps = Path(folder) / "maps.raw"
        maps.write_bytes((np.array([2, 2], dtype="<i4").tobytes() + bytes(4)) * 7)
        subprocess.run(
            [
                "g++",
                "-shared",
                "-fPIC",
                "-std=c++17",
                "-fopenmp",
                "-O3",
                str(R3.parent / "sight.cpp"),
                "-o",
                str(lib),
            ],
            check=True,
        )
        f = ct.CDLL(str(lib)).sight
        ptr, integer = ct.c_void_p, ct.c_int
        f.restype = None
        f.argtypes = [ptr, integer, ct.c_char_p, ptr, ptr, integer, ptr, integer, ptr]
        f(
            data.ctypes.data,
            len(data),
            bytes(maps),
            xyz.ctypes.data,
            directions.ctypes.data,
            len(points),
            targets.ctypes.data,
            len(samples),
            hits.ctypes.data,
        )
    return len(mesh), candidates, hits


def inspect(records):
    meshes = geometry()

    @lru_cache(None)
    def face(tag, axis, level):
        tri = meshes[tag]
        flats = tri[np.all(abs(tri[:, :, axis] - level) < 1e-6, axis=1)]
        if not len(flats):
            raise ValueError((tag, axis, level))
        # 合并相邻三角片，去除同一面内的网格边，保留孔。
        region = sh.coverage_union_all(sh.polygons(np.delete(flats, axis, axis=2)))
        if not region.is_valid:
            raise ValueError(tag)
        return region

    # 直接从总装外表面提取孔，包括底部端口。排除阶梯窗凹角以外的采样点。
    targets, holes, ports = [], {}, []
    for k, axis, level in (
        ("F01", 2, 0),
        ("F02", 2, assembly["outer"][2]),
        ("S02", 1, assembly["outer"][1]),
    ):
        rings = face(k + "/Ply.1", axis, level).interiors
        holes[k] = len(rings)
        for ring in rings:
            polygon = sh.Polygon(ring)
            if k == "S02":
                ports.append(polygon)
            center = np.array(polygon.centroid.coords[0])
            edge = sh.get_coordinates(
                sh.line_interpolate_point(ring, np.arange(56) / 56, normalized=True)
            )
            for t in (0.15, 0.55, 0.91, 0.99):
                pts = center + (edge - center) * t
                pts = pts[sh.contains_xy(polygon, *pts.T)]
                targets.extend(np.insert(pts, axis, level, axis=1))
    if holes != {k: wood[k]["holes"] for k in holes}:
        raise ValueError(holes)

    points, normals = [], []
    grazing, directions, levels, ids = [], [], set(), []
    for row in records:
        b = wood[row["id"]]
        axis = "XYZ".index(row["normal"][0])
        direction = 1 if row["normal"][1] == "+" else -1
        mate, gap = row["mate"]
        lower, thick = b["origin"][2], b["size"][2]
        level = lower + (thick if direction > 0 else 0)
        path = row["plane_ink"]
        for key, tag, depth in [
            ("host", b["id"] + "/Ply.1", level),
            ("mate", mate, level + direction * gap),
        ]:
            footprint = face(tag, axis, depth)
            if not footprint.contains(path):
                raise ValueError(("接合区外", b["id"], row["kind"], tag))
            row[key + "_edge_mm"] = round(footprint.boundary.distance(path), 6)
        # 实面包络八向极值与内部代表点。翻错面作为灵敏度对照。
        coords = sh.get_coordinates(path)
        angles = np.arange(8) * np.pi / 4
        extreme = np.argmax(coords @ np.stack((np.cos(angles), np.sin(angles))), axis=0)
        samples = np.vstack((coords[extreme], path.representative_point().coords[0]))
        # 胶层按空气。靠近狭缝的仰角不可只靠均匀开孔采样。
        if gap > 1e-6:
            n = np.eye(3)[axis] * direction
            grazing.extend(np.insert(samples, axis, level, axis=1) + n * 0.0002)
            directions.extend([n] * len(samples))
            ids.append((b["id"], row["kind"], row["text"]))
            if axis == 2:
                for offset in (
                    0.001,
                    0.014,
                    0.026,
                    0.05,
                    0.09,
                    0.14,
                    0.22,
                    0.34,
                    0.5,
                    0.7,
                    0.9,
                    1.25,
                    1.65,
                    2,
                    2.5,
                    3,
                    3.5,
                ):
                    levels.add(round(level + direction * offset, 6))
        for sign in (direction, -direction):
            n = np.eye(3)[axis] * sign
            z = lower + (thick if sign > 0 else 0)
            points.extend(np.insert(samples, axis, z, axis=1) + n * 0.003)
            normals.extend([n] * len(samples))
    count, tested, hits = rays(meshes, points, normals, targets)
    hits = hits.reshape(len(records), 2, 9)
    failed = [
        (r["id"], r["kind"], r["text"], int(h[0].sum()))
        for r, h in zip(records, hits)
        if h[0].any()
    ]
    print(
        "STEP",
        len(meshes),
        "triangles",
        count,
        "windows",
        holes,
        "targets",
        len(targets),
        "visible",
        failed,
        "opposite",
        int(hits[:, 1].sum()),
        flush=True,
    )
    if not hits[:, 1].any():
        raise ValueError("穿窗暴露或反向对照无效")
    extra = []
    for port in ports:
        x0, _, x1, _ = port.bounds
        for z in sorted(levels):
            xs = np.arange(x0 + 0.05, x1, 0.35)
            extra.extend((x, assembly["outer"][1], z) for x in xs[sh.contains_xy(port, xs, z)])
    _, tested_extra, narrow = rays(meshes, grazing, directions, extra)
    exposed = [(k, int(h.sum())) for k, h in zip(ids, narrow.reshape(-1, 9)) if h.any()]
    print("S02", len(extra), "oblique targets", tested_extra, "rays", exposed, flush=True)
    if failed or exposed or tested_extra == 0:
        raise ValueError("端口斜视暴露或试探无效")
    return {
        "port_detail": {
            "targets": len(extra),
            "marks": len(ids),
            "rays": tested_extra,
            "visible": int(narrow.sum()),
        },
        "opaque_solids": len(meshes),
        "triangles": count,
        "holes": holes,
        "targets": len(targets),
        "samples_per_mark": 9,
        "pairs_per_side": len(records) * 9 * len(targets),
        "rays_both_sides_after_normal_filter": tested,
        "visible": int(hits[:, 0].sum()),
        "opposite_visible": int(hits[:, 1].sum()),
        "contacts": len(records),
        "min_host_mm": min(r["host_edge_mm"] for r in records),
        "min_mate_mm": min(r["mate_edge_mm"] for r in records),
    }
