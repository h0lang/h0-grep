# h0-grep

**An 18.8 KB static literal text search CLI written in 12 lines (1.1 KB) of pure [H0](https://github.com/h0lang/h0) — 10.5× smaller than GNU `grep`, 0.86 ms cold start, 313.8 MiB/s throughput.**

[![h0-grep CI](https://github.com/h0lang/h0-grep/actions/workflows/ci.yml/badge.svg)](https://github.com/h0lang/h0-grep/actions/workflows/ci.yml)
[![Built with H0](https://img.shields.io/badge/built%20with-H0%20Tape-ff4e7f)](https://h0lang.com)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

`h0-grep` compiles 12 lines of pure H0 (`src/h0-grep.h0`, 1,178 bytes) into a single **18.8 KB static Linux ELF64** (or **30.0 KB Windows PE**) binary with **zero external dependencies** and byte-for-byte output compatibility with `grep -Fn`.

---

## Measured Benchmarks (54.00 MiB Server Log · 5,500 Exact Matches · Debian Linux x86-64)

| Metric | **h0-grep** *(12 lines H0)* | GNU `grep` *(C + AVX2/BMH)* | Python 3.9 | Node.js v22 |
| --- | ---: | ---: | ---: | ---: |
| **Static binary / runtime size** | **18.8 KB static** | 198.3 KB *(10.5× larger)* | ~50+ MB | ~100+ MB |
| **Cold start (small file `-Fn`)** | **0.86 ms** *(1.0×)* | 2.34 ms *(2.72× slower)* | 76.16 ms *(88×)* | 171.73 ms *(199×)* |
| **54 MiB scan (`-Fn ERROR`)** | **172.1 ms** *(313.8 MiB/s)* | 2.4 ms *(glibc AVX2/BMH)* | 498.6 ms *(2.90× slower)* | 1,519.6 ms *(8.83× slower)* |
| **Peak memory (RSS)** | **7.4 MB** | 7.4 MB | 7.4 MB | 147.7 MB *(20× more RAM)* |

> Transparent note: GNU `grep` combines Boyer-Moore-Horspool skipping with hand-tuned glibc AVX2 `memchr`, making it unbeatable on large hot-cache files. `h0-grep` showcases what **12 lines / 1.1 KB of zero-dependency H0** delivers: **18.8 KB static footprint**, **2.7× faster cold start than GNU `grep`**, and **313.8 MiB/s** (2.9× faster than Python, 8.8× faster than Node.js at 20× lower RSS).

---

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
