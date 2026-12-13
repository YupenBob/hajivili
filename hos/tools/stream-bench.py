#!/usr/bin/env python3
"""Xvfb 同机对照。原始 CSV 每行一次捕获，独立记录子进程资源和异常。"""
from pathlib import Path
import csv
import datetime
import json
import math
import platform
import statistics
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
build = root / 'hos/build'
bench = build / 'stream/h1_bench'


def describe(data):
    ordered = sorted(data)
    median = statistics.median(ordered)
    p95 = ordered[math.ceil(len(ordered) * .95) - 1]
    return dict(mean=round(statistics.mean(data), 3), p50=median, p95=p95,
                p95_minus_p50=p95 - median, maximum=ordered[-1])


def run(out, link, scene, rgb, pace):
    count = 200 if scene == 'star' else 90
    tag = f'{scene}-{rgb}-{pace}-{link}'
    command = [bench, link, scene, str(rgb), str(count), str(pace)]
    path = out / f'{tag}.csv'
    with path.open('w') as f:
        result = subprocess.run(command, stdout=f, stderr=subprocess.PIPE, check=True, text=True)
    print(' '.join(map(str, command)), 'exit', result.returncode)
    print(result.stderr.strip())
    meta = dict(field.split('=') for field in result.stderr.split())
    stats = {k: (float(v) if k == 'cpu_pct' else int(v)) for k, v in meta.items()
             if k not in ('scene', 'endpoint')}
    with path.open() as f:
        rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(f)]
    assert len(rows) == count and [r['frame'] for r in rows] == list(range(count))
    updates = [r for r in rows if r['packets']]
    assert len(updates) == stats['updates'] and stats['validated_pixels'] == count * 480 * 320
    stats.update({k: describe([r[k] for r in updates]) for k in
                  ('capture_us', 'encode_us', 'decode_ns', 'ack_us', 'input_x11_us',
                   'pixels', 'packets', 'forward_B', 'reverse_B')})
    stats['host_update_hz'] = round(len(updates) * 1e6 / stats['elapsed_us'], 3)
    stats['forward_MB_s'] = round(sum(r['forward_B'] for r in rows) / stats['elapsed_us'], 4)
    stats['retries'] = sum(r['retries'] for r in rows)
    stats['ack_over_33ms'] = sum(r['ack_us'] * 30 > 1000000 for r in updates)
    stats['spi40_payload_over_budget'] = sum(r['pixels'] * 16 * 30 > 40000000 for r in updates)
    if link == 'uart':
        stats['uart921600_payload_over_budget'] = sum(r['forward_B'] * 10 * 30 > 921600 for r in updates)
    print(tag, stats['host_update_hz'], 'host Hz,', stats['forward_MB_s'], 'MB/s,',
          stats['ack_us'], 'capture to ACK (us)', flush=True)
    return tag, stats


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else build / 'bench'
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    print(datetime.datetime.now(datetime.timezone.utc).isoformat(), platform.machine())
    for scene, rgb, pace in [('star', 565, 0), ('dense', 565, 0), ('star', 332, 0),
                             ('dense', 332, 0), ('star', 565, 30)]:
        for link in ('uart', 'udp'):
            tag, stats = run(out, link, scene, rgb, pace)
            results[tag] = stats
    summary = {'host_only': results, 'physical': dict(usb_uart=None, wifi_24GHz=None,
               esp32_fps=None, lcd_latency_us=None, input_to_photon_us=None, minimum_heap_B=None)}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')


if __name__ == '__main__':
    main()
