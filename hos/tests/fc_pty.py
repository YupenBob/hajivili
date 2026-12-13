"""End-to-end HFC1 wire test using a POSIX pseudo-terminal, never a real port."""
import os
import pty
import subprocess
import sys
import tty
from pathlib import Path
from zlib import crc32

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from fc_upload import HEADER, wire

server, probe = sys.argv[1:]
image = Path(probe).read_bytes()
master, slave = pty.openpty()
tty.setraw(slave)
port = os.ttyname(slave)
receiver = subprocess.Popen([server, "--server"], stdin=master, stdout=master)
os.close(master)
try:
    # Bad CRC, dangling escape, overlength and truncated packets must cause no ACK or erase.
    packet = HEADER.pack(b"HFC1", 1, 2, 0, 0, len(image), crc32(image), 0, 0x7e7d) + image[:16]
    broken = bytearray(wire(packet))
    broken[11] ^= 1
    os.write(slave, broken + b"~}~" + wire(packet + bytes(4097)) + wire(packet)[:8] + b"~")
    cmd = [sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "tools/fc_upload.py"),
           "--port", port, "--slot", "2", "--timeout", "0.5", probe]
    for attempt in range(2):
        out = subprocess.run(cmd, text=True, capture_output=True, timeout=25)
        assert out.returncode == 0, (out.stdout, out.stderr)
        assert f"verified slot=2 crc32={crc32(image):08x}" in out.stdout
        if attempt == 0:
            assert "resume=0\n" in out.stdout and "resume=8192\n" in out.stdout, out.stdout
            assert out.stdout.count("resume=8192") == 2, out.stdout
            assert "resync after flash I/O" in out.stderr, out.stderr
            assert "resync after wrong offset" in out.stderr, out.stderr
        else:
            assert "resume=" not in out.stdout
    print(f"PASS PTY CLI {len(image)} B CRC32={crc32(image):08x}, damaged frames, console noise, "
          "DATA/COMMIT ACK loss, failed erase, reboot resume=8192, repeat commit")
finally:
    os.close(slave)
    result = receiver.wait(timeout=10)
    assert result == 0, result
print("PASS boot from PTY uploaded flash slot 2, generation=1, NMI=9 IRQ=9 PRG=$5a")
