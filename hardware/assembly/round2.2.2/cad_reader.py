"""T57 · 以 XCAF 逐组回读旧版与新版独立空间曲线。NOT FOR FABRICATION。"""

from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.IFSelect import IFSelect_RetDone
import cadquery as cq


def groups(path):
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    assert reader.ReadFile(str(path)) == IFSelect_RetDone
    assert reader.Transfer(doc)
    roots = TDF_LabelSequence()
    st.GetFreeShapes(roots)
    assert roots.Length() == 1
    parts = TDF_LabelSequence()
    assert st.GetComponents_s(roots.Value(1), parts)
    shapes = {}
    for k in range(1, parts.Length() + 1):
        label = parts.Value(k)
        ref = TDF_Label()
        assert st.GetReferredShape_s(label, ref)
        name = TDataStd_Name()
        assert ref.FindAttribute(TDataStd_Name.GetID_s(), name)
        tag = name.Get().ToExtString()
        shape = cq.Shape.cast(st.GetShape_s(label))
        shapes[tag] = shape
    return shapes


def coordinates(shape):
    """每条边在等弧长五点采样，对方向和边的排列顺序不敏感。"""
    samples = []
    for edge in shape.Edges():
        ps = tuple(edge.positionAt(t).toTuple() for t in (0, 0.25, 0.5, 0.75, 1))
        samples.append(min(ps, ps[::-1]))
    return sorted(samples)


def check():
    from original import OUT, BEFORE, old
    from star import TAG, palette

    rec = old.read(OUT / "layers.json")
    file = OUT / "engraving.step"
    assert rec["sha256"] == old.sha(file) and old.MARK in file.read_text()
    step = groups(file)
    previous = groups(BEFORE / "engraving.step")
    assert set(step) == set(rec["layers"])
    for k, shape in step.items():
        assert not shape.Solids() and len(shape.Edges()) == rec["layers"][k]["edges"]
    same = (
        set(previous)
        - {side + "-" + tag for side in ("front", "back") for tag in palette.LOGOS}
        - {"front-header"}
    )
    assert (
        same
        == set(rec["unchanged_groups"])
        == set(step) - {"front-" + TAG, "back-" + TAG, "front-header"}
    )
    for key in same:
        assert coordinates(step[key]) == coordinates(previous[key]), key
    print(
        "XCAF named layers",
        len(step),
        "unchanged groups",
        len(same),
        "identical edges",
        sum(len(step[key].Edges()) for key in same),
        flush=True,
    )
    return step
