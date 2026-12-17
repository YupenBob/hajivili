"""正式交审包白名单与逐字节复核。NOT FOR FABRICATION。"""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from guides import HERE, STATUS
from header_guard import check_header
from manual import DOCS, MANUAL


def bundle(path, files, check=False):
    if not check:
        with ZipFile(path, "w") as z:
            z.comment = STATUS.encode()
            for name, data in sorted(files.items()):
                z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        if (
            z.comment != STATUS.encode()
            or z.namelist() != sorted(files)
            or z.testzip()
            or any(z.read(name) != data for name, data in files.items())
        ):
            raise ValueError(path)
    print(path.name, len(files), "files", sha256(path.read_bytes()).hexdigest(), STATUS)


def aliases(root, check):
    files = {"QUICK.md": (HERE / "QUICK.md").read_bytes()}
    for side in ("FRONT", "BACK"):
        stem = f"R3.1.1-ENGRAVE-{side}"
        name = stem + "-QUICK.dxf"
        files[name] = (root / "quick" / name).read_bytes()
        if files[name] != (root / "formal" / "machine" / (stem + ".dxf")).read_bytes():
            raise ValueError(name)
    bundle(root / "R3.1.1-QUICK.zip", files, check)


def formal(root, html, check):
    source = root / "formal"
    files = {
        "README.md": (HERE / "README.md").read_bytes(),
        MANUAL: html.read_bytes(),
        "LICENSE": (DOCS.parent / "LICENSE").read_bytes(),
        "flip.py": (HERE / "flip.py").read_bytes(),
    }
    for name in (
        "layers.csv",
        "part-index.csv",
        "flip-record.json",
        "registration.json",
        "trial-record.json",
        "validation.json",
    ):
        files[name] = (source / name).read_bytes()
    report = json.loads(files["validation.json"])
    if (
        report["status"] != STATUS
        or report["release"] is not None
        or report["flip"]["decision"] != "STOP"
    ):
        raise ValueError("审图状态不符")
    for folder, ops in [
        ("machine", ("ENGRAVE-BACK", "ENGRAVE-FRONT", "CUT-FRONT")),
        ("design", ("DESIGN-BACK", "DESIGN-FRONT")),
    ]:
        names = {f"R3.1.1-{op}.dxf": op for op in ops}
        if set(names) != {file.name for file in (source / folder).iterdir()}:
            raise ValueError(folder)
        for name, op in names.items():
            data = (source / folder / name).read_bytes()
            check_header(data, name)
            if sha256(data).hexdigest() != report["files"][op]["sha256"]:
                raise ValueError(name)
            files[folder + "/" + name] = data
    files["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()
    bundle(root / "R3.1.1-FORMAL.zip", files, check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--html", type=Path, default=DOCS / MANUAL)
    parser.add_argument("--check", action="store_true", help="只回读既有 ZIP")
    parser.add_argument("--aliases", action="store_true", help="另核旧索引兼容包")
    args = parser.parse_args()
    formal(args.out, args.html, args.check)
    if args.aliases:
        aliases(args.out, args.check)
