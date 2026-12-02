# h0-grep

**An 18.8 KB static literal fixed-string search CLI written in 12 lines (1.1 KB) of pure [H0](https://github.com/h0lang/h0) — 10.5× smaller than GNU `grep`, 0.30 ms cold start, and 564 KB peak RAM.**

[![h0-grep CI](https://github.com/h0lang/h0-grep/actions/workflows/ci.yml/badge.svg)](https://github.com/h0lang/h0-grep/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/h0lang/h0-grep?label=release)](https://github.com/h0lang/h0-grep/releases/latest)
[![Built with H0](https://img.shields.io/badge/built%20with-H0%20Tape-ff4e7f)](https://h0lang.com)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

`h0-grep` compiles 12 lines of pure H0 (`src/h0-grep.h0`, 1,178 bytes) into a single **18.8 KB static Linux ELF64** (or **30.0 KB Windows PE**) binary with **zero external dependencies** and byte-for-byte output compatibility with `grep -Fn` (literal fixed-string matching with optional line numbers).

> Prebuilt Linux x64 and Windows x64 binaries are attached to [GitHub Releases](https://github.com/h0lang/h0-grep/releases/latest).

---

## Measured Benchmarks (54.00 MiB server log with 5,500 matches on Debian Linux x86-64)

All runs write matched output to a real file (avoiding `/dev/null` short-circuiting). Wall time (median of 7 runs; 15 for cold start) and true peak memory (`ru_maxrss`) are measured directly via a tiny C `vfork`+`wait4` harness.

| Metric | **h0-grep** *(12 lines H0)* | GNU `grep` *(C + AVX2/BMH)* | Python 3.9 | Node.js v22 |
| --- | ---: | ---: | ---: | ---: |
| **Static binary / runtime size** | **18.8 KB static** | 198.3 KB *(10.5× larger)* | ~50+ MB | ~100+ MB |
| **Cold start (small file `-Fn`)** | **0.30 ms** *(**560 KB** RSS)* | 1.14 ms *(3.8×, 1.89 MB)* | 71.70 ms *(239×, 7.15 MB)* | 228.30 ms *(761×, 42.4 MB)* |
| **54 MiB scan (`-Fn ERROR`)** | **807.9 ms** *(66.8 MiB/s)* | 80.9 ms *(667.8 MiB/s)* | 1,109.8 ms *(48.7 MiB/s, 1.37×)* | 1,442.2 ms *(37.4 MiB/s, 1.78×)* |
| **Peak memory (true `vfork` RSS)** | **564 KB** *(0.55 MB)* | 2,008 KB *(1.96 MB, 3.6×)* | 7,272 KB *(7.10 MB, 12.9×)* | 152,108 KB *(148.5 MB, **270×**)* |

> Transparent note: GNU `grep` combines Boyer-Moore-Horspool skipping with hand-tuned glibc AVX2 `memchr`, making it ~10× faster on multi-megabyte hot-cache scans. `h0-grep` is a literal fixed-string (`-F`, `-n`) showcase demonstrating what **12 lines / 1.1 KB of zero-dependency H0** achieves: an **18.8 KB static binary**, **564 KB peak RSS** (3.6× less RAM than GNU `grep`, 270× less than Node.js), **3.8× faster cold start than GNU `grep`**, and faster 54 MiB scanning than Python and Node.js.

---

## Find errors in a build log

Install from the [Debian or Ubuntu x64 package](https://github.com/h0lang/h0/releases/tag/v0.1.1) or the [Windows Scoop bucket](https://github.com/h0lang/scoop-h0). From the directory containing your log, run:

```sh
h0-grep -Fn ERROR build.log
```

For a log whose second line is `ERROR tests failed`, the command prints:

```text
2:ERROR tests failed
```

The search is case-sensitive and treats the pattern as literal text. A successful match returns exit code 0. No matches returns exit code 1.

## Build & Run

```sh
git clone https://github.com/h0lang/h0.git
git clone https://github.com/h0lang/h0-grep.git
cd h0-grep
../h0/h0 build src/h0-grep.h0 -o h0-grep
./h0-grep -Fn ERROR /var/log/app.log
```

## License

Apache 2.0 — part of the [Project H0](https://h0lang.com) native ecosystem.
