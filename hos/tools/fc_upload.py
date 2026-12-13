#!/usr/bin/env python3
"""HajiVILI-H1 HFC1 serial uploader. Local, authorized iNES files only."""
import argparse
from pathlib import Path
import secrets
import struct
import sys
import time
from zlib import crc32

SECTOR = 4096
MAX_SIZE = 512 * 1024 - SECTOR
HEADER = struct.Struct("<4sBBBBIIII")
BEGIN, DATA, COMMIT, RESTART = range(1, 5)
OK, DONE, BAD_REQUEST, BAD_IMAGE, OFFSET, IO, CHECKSUM, MISSING = range(8)
ERRORS = ("ok", "done", "bad request", "unsupported image", "wrong offset",
          "flash I/O", "image checksum", "missing")


def wire(raw):
    raw += struct.pack("<I", crc32(raw))
    return b"~" + raw.replace(b"}", b"}]").replace(b"~", b"}^") + b"~"


def replies(port, deadline):
    buf = bytearray()
    armed = escape = False
    while time.monotonic() < deadline:
        for byte in port.read(min(256, port.in_waiting or 1)):
            if byte == 126:
                if (armed and not escape and len(buf) == HEADER.size + 4 and
                        crc32(buf[:-4]) == int.from_bytes(buf[-4:], "little")):
                    yield HEADER.unpack_from(buf)
                armed, escape = True, False
                buf.clear()
            elif armed:
                if len(buf) >= HEADER.size + 4:
                    armed = False
                elif escape:
                    escape = False
                    armed = byte in (93, 94)
                    buf.append(byte ^ 32)
                elif byte == 125:
                    escape = True
                else:
                    buf.append(byte)


def upload(port, image, slot, restart=False, timeout=4, retries=4):
    size, digest = len(image), crc32(image)
    print(f"slot={slot} size={size} crc32={digest:08x}")
    token = secrets.randbits(32)

    def exchange(op, pos, body):
        nonlocal token
        token = (token + 1) & 0xffffffff
        packet = HEADER.pack(b"HFC1", op, slot, 0, 0, size, digest, pos, token)
        packet = wire(packet + body)
        for _ in range(retries + 1):
            if port.write(packet) != len(packet):
                raise OSError("short serial write")
            for reply in replies(port, time.monotonic() + timeout):
                magic, code, target, result, reserved, n, crc, offset, seq = reply
                if (magic, code, target, reserved, n, crc, seq) == (
                        b"HFC1", op | 128, slot, 0, size, digest, token):
                    return result, offset
        raise TimeoutError("no matching ACK, return to Home and rerun to resume")

    for attempt in range(retries + 1):
        status, pos = exchange(RESTART if restart else BEGIN, 0, image[:16])
        restart = False
        if status == OK:
            if pos > size or (pos != size and pos % SECTOR):
                raise ValueError("invalid resume offset")
            print(f"resume={pos}", flush=True)
            while pos < size:
                chunk = image[pos:pos+SECTOR]
                status, end = exchange(DATA, pos, chunk)
                if status != OK or end != pos + len(chunk):
                    break
                pos = end
                print(f"\r{pos}/{size}", end="", flush=True)
            else:
                status, pos = exchange(COMMIT, size, b"")
            print()
        if status == DONE and pos == size:
            print(f"verified slot={slot} crc32={digest:08x}")
            return
        reason = ERRORS[status] if status < len(ERRORS) else "unknown status"
        if status not in (IO, BAD_REQUEST, OFFSET, CHECKSUM) or attempt == retries:
            raise ValueError(f"upload failed ({reason}), no confirmed commit")
        restart = status == CHECKSUM
        print(f"resync after {reason}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--slot", type=int, choices=range(1, 5), required=True)
    parser.add_argument("--port", required=True)
    parser.add_argument("--restart", action="store_true", help="discard incomplete prefix")
    parser.add_argument("--timeout", type=float, default=4.0)
    args = parser.parse_args()
    if not 0.1 <= args.timeout <= 60:
        parser.error("timeout outside 0.1..60 seconds")
    with args.image.open("rb") as src:
        image = src.read(MAX_SIZE + 1)
    if not 16 <= len(image) <= MAX_SIZE or image[:4] != b"NES\x1a":
        parser.error("bad iNES magic or size")
    if len(image) != 16 + (512 if image[6] & 4 else 0) + image[4]*16384 + image[5]*8192:
        parser.error("iNES length mismatch")
    import serial
    with serial.Serial(port=None, baudrate=115200, timeout=0.05, write_timeout=3) as port:
        port.dtr = port.rts = False
        port.port = args.port
        port.open()
        upload(port, image, args.slot, args.restart, args.timeout)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError) as exc:
        sys.exit(str(exc))
