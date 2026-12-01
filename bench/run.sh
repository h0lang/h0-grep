#!/usr/bin/env bash
set -euo pipefail
BIN="${1:-./h0-grep}"

LC_ALL=C python3 - "$BIN" <<'PY'
import os, re, shutil, statistics, subprocess, sys, tempfile, time

H0 = sys.argv[1]
MEAS_C = r"""
#define _GNU_SOURCE
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <time.h>
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    pid_t pid = vfork();
    if (pid == 0) { execvp(argv[1], argv + 1); _exit(127); }
    int st = 0; struct rusage ru;
    wait4(pid, &st, 0, &ru);
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double ms = (t1.tv_sec - t0.tv_sec) * 1000.0 + (t1.tv_nsec - t0.tv_nsec) / 1e6;
    int rc = WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
    fprintf(stderr, "MEAS_MS=%.3f MEAS_RSS_KB=%ld MEAS_RC=%d\n", ms, ru.ru_maxrss, rc);
    return rc;
}
"""

with tempfile.TemporaryDirectory() as td:
    meas = None
    if shutil.which("gcc"):
        mc, mb = os.path.join(td, "meas.c"), os.path.join(td, "meas")
        open(mc, "w").write(MEAS_C)
        if subprocess.run(["gcc", "-O2", "-s", mc, "-o", mb]).returncode == 0:
            meas = mb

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
    outf = os.path.join(td, "out.txt")
    sz_mb = os.path.getsize(big) / (1024 * 1024)
    print(f"h0-grep binary: {os.path.getsize(H0):,} B ({os.path.getsize(H0)/1024:.1f} KB) | Corpus: {sz_mb:.2f} MiB")

    def run_once(cmd):
        with open(outf, "wb") as fout:
            if meas:
                p = subprocess.run([meas] + cmd, stdout=fout, stderr=subprocess.PIPE, check=True)
                m = re.search(r"MEAS_MS=([0-9.]+)\s+MEAS_RSS_KB=(\d+)", p.stderr.decode())
                return float(m.group(1)), int(m.group(2))
            t0 = time.perf_counter()
            subprocess.run(cmd, stdout=fout, check=True)
            return (time.perf_counter() - t0) * 1000.0, 0

    def bench(cmd, runs=5):
        run_once(cmd)
        ts, rs = [], []
        for _ in range(runs):
            ms, rss = run_once(cmd)
            ts.append(ms); rs.append(rss)
        return statistics.median(ts), int(statistics.median(rs))

    targets = [
        ("h0-grep", [H0, "-Fn", "ERROR", big]),
        ("GNU grep", ["grep", "-Fn", "ERROR", big]),
        ("Python 3", ["python3", "-c", "import sys\nwith open(sys.argv[1],'rb') as f:\n for i,l in enumerate(f,1):\n  if b'ERROR' in l: sys.stdout.buffer.write(f'{i}:'.encode()+l)", big]),
    ]
    if shutil.which("node"):
        targets.append(("Node.js", ["node", "-e", "const fs=require('fs');const lines=fs.readFileSync(process.argv[1],'utf8').split('\\n');let out=[];for(let i=0;i<lines.length;i++)if(lines[i].includes('ERROR'))out.push((i+1)+':'+lines[i]);process.stdout.write(out.join('\\n')+'\\n')", big]))
    for name, cmd in targets:
        m, r = bench(cmd)
        rs = f" | RSS {r:,} KB ({r/1024:.2f} MB)" if r else ""
        print(f"  {name:10s} | {m:7.1f} ms | {sz_mb/(m/1000):7.1f} MiB/s{rs}")
PY
