"""核对安装来源及原始 HEADER。缺失的变量不能由 ezdxf 读入时的默认值补齐。"""

from base64 import urlsafe_b64encode
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import distribution
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path

from guides import R3

# 原版 ezdxf 1.4.5 wheel 的两处变量定义，须与本地 RECORD 同时相符。
PINNED = {
    "ezdxf/sections/headervars.py": "476a4e9aa5c816e70ac35941611c06cad609881172cd31c95ba7c7da35d6e12a",
    "ezdxf/addons/dwg/header_section.py": "18b02509ffcb884f829dca7ab4952fd844a1aab02479f92458e7c43113b4d88b",
}
GLYPH = b"$LIGHTGLYPHDISPLAY"


def check_dependency():
    dist = distribution("ezdxf")
    package = Path(dist.locate_file("ezdxf")).resolve()
    if dist.version != "1.4.5" or Path(find_spec("ezdxf").origin).resolve().parent != package:
        raise ValueError("ezdxf 版本或导入路径与 1.4.5 安装记录不符")
    sources = {str(f): f for f in dist.files or [] if f.parts[0] == "ezdxf" and f.suffix == ".py"}
    actual = {p.relative_to(package.parent).as_posix() for p in package.rglob("*.py")}
    if not PINNED.keys() <= sources.keys() or actual != sources.keys():
        raise ValueError("ezdxf 源文件清单与 RECORD 不符")
    for name, item in sources.items():
        digest = sha256(item.read_binary())
        encoded = urlsafe_b64encode(digest.digest()).decode("ascii").rstrip("=")
        if (
            not item.hash
            or item.hash.mode != "sha256"
            or item.hash.value != encoded
            or (name in PINNED and digest.hexdigest() != PINNED[name])
        ):
            raise ValueError(f"ezdxf 源文件摘要异常 {name}")
    print("ezdxf", dist.version, package, "RECORD SHA-256 OK", len(sources), "sources", flush=True)


def header_variables(data, name):
    # 按 DXF 组码和值成对读取。禁止把注释、图元或其他段中的同名字符串计入。
    stream = BytesIO(data)
    tags = ((int(code), value.rstrip(b"\r\n")) for code, value in zip(stream, stream, strict=True))
    if (
        next(tags, (None,))[0] != 999
        or next(tags, None) != (0, b"SECTION")
        or next(tags, None) != (2, b"HEADER")
    ):
        raise ValueError(f"{name} HEADER 段缺失")
    variables = {}
    current = None
    for code, value in tags:
        if (code, value) == (0, b"ENDSEC"):
            break
        if code == 9:
            if value in variables:
                raise ValueError(f"{name} HEADER 重复变量 {value!r}")
            current = variables[value] = []
        elif current is None or code == 0:
            raise ValueError(f"{name} HEADER 格式错误")
        else:
            current.append((code, value))
    else:
        raise ValueError(f"{name} HEADER 段未结束")
    if variables.get(GLYPH) != [(280, b"1")]:
        raise ValueError(f"{name} HEADER 要求 {GLYPH.decode()} 组码 280 值 1")
    return frozenset(variables)


@lru_cache(maxsize=1)
def reference_names():
    return header_variables((R3 / "design" / "MASTER.dxf").read_bytes(), "R3 MASTER")


def check_header(data, name):
    # 对照未经本轮写出器处理的 R3 原图，防止同一依赖自证正确。
    difference = header_variables(data, name) ^ reference_names()
    if difference:
        raise ValueError(f"{name} HEADER 变量与 R3 不符 {sorted(difference)}")
