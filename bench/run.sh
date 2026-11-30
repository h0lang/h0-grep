#!/usr/bin/env bash
set -euo pipefail
BIN="${1:-./h0-grep}"

python3 - "$BIN" <<'PY'
import os, shutil, statistics, subprocess, sys, tempfile, time

H0 = sys.argv[1]
with tempfile.TemporaryDirectory() as td:
    big = os.path.join(td, "bench.log")
    chunk = []
    for i in range(1000):
        if i % 100 == 42:
            chunk.append(f"2026-12-01T00:00:00Z ERROR [worker-{i:03d}] upstream connection reset by peer req_id=abcd1234efgh5678\n")
        else:
            chunk.append(f"2026-12-01T00:00:00Z INFO  [worker-{i:03d}] handled GET /api/v1/items/200 ok latency=1.2ms req_id=0000{i:04d}\n")
    block = "".join(chunk)
    with open(big, "w", encoding="utf-8") as f:
        for _ in range(550): f.write(block)
    sz_mb = os.path.getsize(big) / (1024 * 1024)
    print(f"h0-grep binary: {os.path.getsize(H0):,} B ({os.path.getsize(H0)/1024:.1f} KB) | Corpus: {sz_mb:.2f} MiB")

    def meas(cmd, runs=5):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, check=True)
        ts = []
        for _ in range(runs):
            t0 = time.perf_counter()
            subprocess.run(cmd, stdout=subprocess.DEVNULL, check=True)
            ts.append((time.perf_counter() - t0) * 1000.0)
        return statistics.median(ts)

    targets = [
        ("h0-grep", [H0, "-Fn", "ERROR", big]),
        ("GNU grep", ["grep", "-Fn", "ERROR", big]),
        ("Python 3", ["python3", "-c", "import sys\nwith open(sys.argv[1],'rb') as f:\n for i,l in enumerate(f,1):\n  if b'ERROR' in l: sys.stdout.buffer.write(f'{i}:'.encode()+l)", big]),
    ]
    if shutil.which("node"):
        targets.append(("Node.js", ["node", "-e", "const fs=require('fs');const lines=fs.readFileSync(process.argv[1],'utf8').split('\\n');let out=[];for(let i=0;i<lines.length;i++)if(lines[i].includes('ERROR'))out.push((i+1)+':'+lines[i]);process.stdout.write(out.join('\\n')+'\\n')", big]))
    for name, cmd in targets:
        m = meas(cmd)
        print(f"  {name:10s} | {m:7.1f} ms | {sz_mb/(m/1000):7.1f} MiB/s")
PY
