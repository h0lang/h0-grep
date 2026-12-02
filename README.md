# h0-grep

**A native text search CLI in [H0](https://github.com/h0lang/h0), with basic and extended regular expressions, fixed strings, context output, and recursive search.**

[![h0-grep CI](https://github.com/h0lang/h0-grep/actions/workflows/ci.yml/badge.svg)](https://github.com/h0lang/h0-grep/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/h0lang/h0-grep?label=release)](https://github.com/h0lang/h0-grep/releases/latest)
[![Built with H0](https://img.shields.io/badge/built%20with-H0%20Tape-ff4e7f)](https://h0lang.com)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

The native H0 compiler builds a standalone Linux x64 or Windows x64 executable from `src/h0-grep.h0`. The search engine uses H0's standard byte, stream, and regex routines.

## Usage

```sh
h0-grep -nE 'ERROR|WARN' build.log
h0-grep -F -f needles.txt -r --include='*.log' logs/
h0-grep -nC2 -m3 'timeout' server.log
h0-grep -oib 'request-[0-9][0-9]*' server.log
```

| Task | Options |
| --- | --- |
| Choose a pattern syntax | `-G` basic regex, `-E` extended regex, `-F` fixed bytes |
| Supply patterns and select lines | `-e`, `-f`, `-i`, `-v`, `-w`, `-x` |
| Choose the output | `-n`, `-b`, `-H`, `-h`, `-o`, `-c`, `-l`, `-L`, `-q`, `-T`, `--label` |
| Limit results and show context | `-m`, `-A`, `-B`, `-C`, `--group-separator`, `--no-group-separator` |
| Control traversal | `-r`, `-R`, `-d`, `-D`, `--include`, `--exclude`, `--exclude-from`, `--exclude-dir` |
| Control binary and terminal output | `-a`, `-I`, `-z`, `-Z`, `-s`, `--binary-files`, `--color=always` |

The default pattern syntax is BRE. Use `-` for standard input. With `-r` and no file operands, the search starts in the working directory. On Linux, `-m` leaves seekable standard input positioned after the final selected line. Exit status is 0 for selected lines, 1 for no selected lines, and 2 for an error. In quiet mode, a selected line takes precedence over errors.

Regular expressions support alternation, groups, character classes, repetitions, and word-boundary escapes. Case folding and named POSIX classes use ASCII ranges. The regex engine reads UTF-8 scalars, and fixed patterns match bytes. PCRE `-P` and numeric backreferences return an unsupported-pattern error. Automatic color uses plain output, and explicit color uses the default palette. Records are capped at 64 MiB and patterns at 65,536 bytes. Recursive scans allow up to 128 levels and 100,000 directory visits. Linux also detects ancestor cycles by directory identity.

## Build and test

```sh
git clone https://github.com/h0lang/h0.git
git clone https://github.com/h0lang/h0-grep.git
cd h0-grep
../h0/h0 build src/h0-grep.h0 -o h0-grep
./h0-grep -Fn ERROR build.log
python3 tests/test-grep.py ./h0-grep --reference /usr/bin/grep
```

On Windows, build with `..\\h0\\h0.cmd build src\\h0-grep.h0 -o h0-grep.exe` and run `python tests/test-grep.py h0-grep.exe`. The reference argument is optional.

## v0.1.0 fixed-string benchmark

These measurements are for the original 12-line fixed-string version on a 54 MiB server log with 5,500 matches. Each run writes its output to a real file. Wall time is the median of seven runs, or 15 for cold start. Peak memory is measured with a C `vfork` and `wait4` harness.

| Metric | **h0-grep** *(12 lines H0)* | GNU `grep` *(C + AVX2/BMH)* | Python 3.9 | Node.js v22 |
| --- | ---: | ---: | ---: | ---: |
| **Static binary / runtime size** | **18.8 KB static** | 198.3 KB *(10.5× larger)* | ~50+ MB | ~100+ MB |
| **Cold start (small file `-Fn`)** | **0.30 ms** *(**560 KB** RSS)* | 1.14 ms *(3.8×, 1.89 MB)* | 71.70 ms *(239×, 7.15 MB)* | 228.30 ms *(761×, 42.4 MB)* |
| **54 MiB scan (`-Fn ERROR`)** | **807.9 ms** *(66.8 MiB/s)* | 80.9 ms *(667.8 MiB/s)* | 1,109.8 ms *(48.7 MiB/s, 1.37×)* | 1,442.2 ms *(37.4 MiB/s, 1.78×)* |
| **Peak memory (true `vfork` RSS)** | **564 KB** *(0.55 MB)* | 2,008 KB *(1.96 MB, 3.6×)* | 7,272 KB *(7.10 MB, 12.9×)* | 152,108 KB *(148.5 MB, **270×**)* |

## License

Apache 2.0. Part of the [Project H0](https://h0lang.com) native ecosystem.
