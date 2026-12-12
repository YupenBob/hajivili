"""T61 归档与空目录重建对照。适用于本版 OCCT、ezdxf 与 PDF 输出，NOT FOR FABRICATION。"""

from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys

import pypdfium2 as pdfium
from pypdf import PdfReader


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive(root):
    manifest = json.loads((root / "sha256.json").read_text())
    assert manifest["status"] == "NOT FOR FABRICATION"
    hashes = manifest["sha256"]
    assert set(hashes) | {"sha256.json"} == {
        p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
    }
    for name, value in hashes.items():
        assert digest((root / name).read_bytes()) == value, name
    assert (
        json.loads((root / "render.json").read_text())["assembly"]
        == hashes["HajiVILI-H1-R3.step"]
    )
    return hashes


def dxf(data):
    # CLASSES 段逐类排序并保留重数。实体段和表项顺序不变。
    head, sep, rest = data.partition(b"  2\nCLASSES\n")
    classes, end, tail = rest.partition(b"  0\nENDSEC\n")
    assert sep and end and classes.startswith(b"  0\nCLASS\n")
    records = classes.split(b"  0\nCLASS\n")[1:]
    data = (
        head + sep + b"".join(b"  0\nCLASS\n" + c for c in sorted(records)) + end + tail
    )
    # 忽略两项日期、两项 GUID 和 ezdxf 版本签名中的生成时间。
    data = re.sub(
        rb"(\$(?:TDCREATE|TDUPDATE|FINGERPRINTGUID|VERSIONGUID)\r?\n +(?:40|2)\r?\n)[^\r\n]+",
        rb"\1<generated>",
        data,
    )
    return re.sub(rb"1\.4\.5 @ \d{4}-\d\d-\d\dT[\d:.+]+", b"1.4.5 @ generated", data)


def step(data):
    # 完整保留几何与产品树。尾部样式引用按内容展开，保留目标实体号和重数。
    data = re.sub(
        rb"(FILE_NAME\('Open CASCADE Shape Model',')\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d'",
        rb"\1generated'",
        data,
        count=1,
    )
    mark = re.search(
        rb"(?m)^#\d+ = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION", data
    )
    if not mark:
        return data, Counter()
    prefix, tail = data[: mark.start()], data[mark.start() :]
    assert tail.rstrip().endswith(b"ENDSEC;\nEND-ISO-10303-21;")
    styles = {}
    for statement in tail.split(b"ENDSEC;")[0].strip().rstrip(b";").split(b";"):
        ident, content = statement.strip().split(b" = ", 1)
        assert ident not in styles and re.fullmatch(rb"#\d+", ident)
        styles[ident] = re.sub(rb"\s+", b"", content)

    @lru_cache(None)
    def expand(ident):
        return re.sub(
            rb"#\d+", lambda m: expand(m[0]) if m[0] in styles else m[0], styles[ident]
        )

    return prefix, Counter(expand(i) for i in styles)


def pages(path):
    doc = pdfium.PdfDocument(path)
    reader = PdfReader(path)
    assert len(doc) == len(reader.pages)
    for page, obj in zip(doc, reader.pages):
        # 对比完整页面指令，FormXob 资源名由内嵌流内容替代。再按 144 dpi 对比像素。
        def image_ref(match):
            image = obj["/Resources"]["/XObject"][match[0].decode()]
            return digest(image._data).encode()  # 直接核对嵌入资源的压缩字节

        stream = re.sub(
            rb"/FormXob\.[0-9a-f]{32}", image_ref, obj.get_contents().get_data()
        )
        bitmap = page.render(scale=2)
        yield page.get_size(), digest(stream), digest(bitmap.buffer)
        bitmap.close()
        page.close()
    doc.close()


def compare(left, right):
    a, b = archive(left), archive(right)
    assert a.keys() == b.keys() and len(a) == 567
    same, checked = Counter(), Counter()
    for name in sorted(a):
        x, y = left / name, right / name
        ext = x.suffix
        if a[name] == b[name]:
            same[ext] += 1
            continue
        if ext == ".pdf":
            old, new = list(pages(x)), list(pages(y))
            assert old == new, name
            print("PDF streams and 144 dpi pixels match", name, len(old))
        elif ext in (".step", ".dxf"):
            normalize = step if ext == ".step" else dxf
            assert normalize(x.read_bytes()) == normalize(y.read_bytes()), name
        elif name == "render.json":
            u, v = json.loads(x.read_bytes()), json.loads(y.read_bytes())
            del u["assembly"], v["assembly"]
            assert u == v
        else:
            raise ValueError(name)
        checked[ext] += 1
    print("Identical bytes", dict(same))
    print("Normalized checks", dict(checked))
    print("T61 BOTH MANIFESTS AND ALL OUTPUTS CHECKED / NOT FOR FABRICATION")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("需要启用断言")
    compare(*map(Path, sys.argv[1:]))
