#!/usr/bin/env python3
"""按相同的 R1 RGB565 回放测 JPEG 帧内编码（MJPEG 负载）与 QOI。仅桌面候选评估。"""
import io
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time
from PIL import Image, __version__

build = Path(__file__).resolve().parents[1] / 'build'
fixture = build / 'stream-star.rgb565'
if len(sys.argv) == 1:
    subprocess.run([build / 'stream/h1_bench', 'udp', 'star', '565', '200', '0', fixture],
                   stdout=subprocess.DEVNULL, check=True)
    for codec in ['JPEG', 'QOI']:
        subprocess.run([sys.executable, __file__, codec], check=True)
else:
    fmt = sys.argv[1]
    sizes, enc, dec = [], [], []
    with fixture.open('rb') as f:
        for i in range(200):
            frame = Image.frombytes('RGB', (480, 320), f.read(307200), 'raw', 'BGR;16')
            packet = io.BytesIO()
            t = time.process_time_ns()
            frame.save(packet, format=fmt, quality=70)
            mid = time.process_time_ns()
            result = Image.open(packet)
            result.load()
            end = time.process_time_ns()
            assert result.size == frame.size
            if fmt == 'QOI':
                assert result.tobytes() == frame.tobytes()
            sizes.append(len(packet.getvalue()))
            enc.append((mid - t) / 1000)
            dec.append((end - mid) / 1000)
    print('Pillow', __version__, fmt, 'frames', len(sizes), 'payload_mean_B', statistics.mean(sizes),
          'payload_max_B', max(sizes), 'encode_cpu_mean_us', round(statistics.mean(enc), 2),
          'decode_cpu_mean_us', round(statistics.mean(dec), 2), 'process_maxrss_KiB',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
