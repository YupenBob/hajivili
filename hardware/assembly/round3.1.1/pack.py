"""仅打包白名单文件，固定 ZIP 顺序和时间以便复核。"""
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from pathlib import Path
from guides import HERE, STATUS


def bundle(path, files):
    with ZipFile(path, "w") as z:
        z.comment = STATUS.encode()
        for file, name in sorted(files, key=lambda item: item[1]):
            z.writestr(ZipInfo(name), file.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        if z.testzip() or any(z.read(name) != file.read_bytes() for file, name in files):
            raise ValueError(path)
        print(path.name, len(files), "files", STATUS)


def quick(root):
    files = [(HERE / "QUICK.md", "QUICK.md"),
             (HERE / "results" / "formal" / "marks.csv", "marks.csv")]
    for side in ("FRONT", "BACK"):
        name = f"R3.1.1-ENGRAVE-{side}-QUICK.dxf"
        files.append((root / "quick" / name, name))
    bundle(root / "R3.1.1-QUICK.zip", files)


if __name__ == "__main__":
    quick(HERE / "results")
