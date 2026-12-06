"""Check the native executable and optionally compare it with GNU grep."""

import argparse
import os
from pathlib import Path
import random
import subprocess
import tempfile


DATA = b"Alpha\nxx ERROR aa\nok error 12\nabc abc\n\nalpha\nfooBAR\n"
CONTEXT = b"a\nb\nHIT\nc\nd\ne\nHIT\nf\ng\n"
COLOR = b"\x1b[01;31m\x1b[Kabc\x1b[m\x1b[K"
BINARY_ACROSS_REFILLS = b"a" * 70000 + b"\x00" + b"b" * 70000 + b"ERROR\n"


def invoke(executable, arguments, cwd, data, *, timeout=8):
    env = dict(os.environ, LC_ALL="C")
    for name in ("GREP_OPTIONS", "GREP_COLOR", "GREP_COLORS", "POSIXLY_CORRECT"):
        env.pop(name, None)
    return subprocess.run(
        [str(executable), *arguments], input=data, capture_output=True,
        env=env, cwd=cwd, timeout=timeout,
    )


def fixtures(root):
    for filename, data in {
        "a.txt": DATA, "b.txt": b"b no\n", "patterns": b"ERROR\nalpha\n",
        "empty": b"", "last": b"abc", "binary": b"first ERROR\nother\x00ERROR\n",
        "exclude": b"*.dat\n", "context-a": b"one\nHIT\n", "context-b": b"HIT\ntwo\n",
    }.items():
        (root / filename).write_bytes(data)
    for filename in ("top.txt", "child/a.txt", "child/b.dat", "skip/c.txt"):
        path = root / "tree" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"first\nHIT\n")


def assert_case(executable, cwd, arguments, data, code, stdout, stderr=None):
    result = invoke(executable, arguments, cwd, data)
    actual = result.stdout
    if "-r" in arguments or "-R" in arguments:
        actual = b"".join(sorted(actual.splitlines(keepends=True)))
    assert (result.returncode, actual) == (code, stdout), (
        arguments, result.returncode, actual, result.stderr, code, stdout
    )
    if stderr is not None:
        assert stderr in result.stderr, (arguments, stderr, result.stderr)


def golden(executable, cwd):
    cases = [
        (["--version"], None, 0, b"h0-grep 0.2.2\n"),
        (["ERROR"], DATA, 0, b"xx ERROR aa\n"),
        (["-Fn", "ERROR", "a.txt"], None, 0, b"2:xx ERROR aa\n"),
        (["-in", "error"], DATA, 0, b"2:xx ERROR aa\n3:ok error 12\n"),
        (["-i", "--no-ignore-case", "error"], DATA, 0, b"ok error 12\n"),
        (["-G", r"\(ER\|alpha\)"], DATA, 0, b"xx ERROR aa\nalpha\n"),
        (["-En", "^alpha$"], DATA, 0, b"6:alpha\n"),
        (["-Eo", "[a-z]+"], DATA, 0, b"lpha\nxx\naa\nok\nerror\nabc\nabc\nalpha\nfoo\n"),
        (["-G", "x^"], b"x^\nx\n", 0, b"x^\n"),
        (["-G", "$x"], b"x\n$x\n", 0, b"$x\n"),
        (["-G", r"\(a\)\{2\}"], b"a\naa\n", 0, b"aa\n"),
        (["-Eo", "(a|aa)"], b"aaaaa\n", 0, b"aa\naa\na\n"),
        (["-Eo", "[[:digit:]]+"], DATA, 0, b"12\n"),
        (["-Eoi", "[[:upper:]]+"], b"Ab cd !\n", 0, b"Ab\ncd\n"),
        (["-Eo", r"\babc\b"], DATA, 0, b"abc\nabc\n"),
        (["-Eo", r"\<word\>"], b"word wordy sword .word\n", 0, b"word\nword\n"),
        (["-Eo", r"\Babc"], b"xabc\nabc\n", 0, b"abc\n"),
        (["-Eo", r"\w+"], b"foo_bar 9!\n", 0, b"foo_bar\n9\n"),
        (["-w", "abc"], b"xabc abc\nxabc\nabc.\n", 0, b"xabc abc\nabc.\n"),
        (["-Fx", "abc"], b"abc\nabc abc\n", 0, b"abc\n"),
        (["-Ew", "[^a]{0,2}"], b" a\n", 0, b" a\n"),
        (["-Eow", "[^a]{0,2}"], b" a\n", 0, b""),
        (["-Ewc", "[^a]{0,2}"], b" a\n", 0, b"1\n"),
        (["-Ewv", "[^a]{0,2}"], b" a\n", 1, b""),
        (["-Ew", "[^a]{0,2}"], b"a\n", 1, b""),
        (["-Ew", ".{0,2}"], b" aaa\n", 0, b" aaa\n"),
        (["-v", "abc"], b"abc\nother\n\n", 0, b"other\n\n"),
        (["-vo", "abc"], b"abc\nother\n", 0, b""),
        (["-ob", "abc"], b"space abc abc", 0, b"6:abc\n10:abc\n"),
        (["-o", "^"], DATA, 0, b""),
        (["-o", "a*"], b"xaaax\n", 0, b"aaa\n"),
        (["-f", "patterns"], DATA, 0, b"xx ERROR aa\nalpha\n"),
        (["-f", "-"], b"abc\n", 1, b""),
        (["-f", "empty"], DATA, 1, b""),
        (["-vf", "empty"], DATA, 0, DATA),
        (["-e", "ERROR\nfooBAR", "-e", "^alpha$"], DATA, 0, b"xx ERROR aa\nalpha\nfooBAR\n"),
        (["-F", "--", "-"], b"-\nabc\n", 0, b"-\n"),
        (["-Fn", "한글"], "first\n한글 grep\n".encode(), 0, "2:한글 grep\n".encode()),
        (["-F", "abc", "last"], None, 0, b"abc\n"),
        (["-Hnb", "ERROR"], DATA, 0, b"(standard input):2:6:xx ERROR aa\n"),
        (["-H", "--label=sample", "abc"], DATA, 0, b"sample:abc abc\n"),
        (["-c", "abc", "a.txt", "b.txt"], None, 0, b"a.txt:1\nb.txt:0\n"),
        (["-h", "abc", "a.txt", "b.txt"], None, 0, b"abc abc\n"),
        (["-lZ", "abc", "a.txt", "b.txt"], None, 0, b"a.txt\x00"),
        (["-L", "abc", "a.txt", "b.txt"], None, 0, b"b.txt\n"),
        (["-L", "abc", "b.txt"], None, 1, b"b.txt\n"),
        (["-q", "abc", "missing", "a.txt"], None, 0, b""),
        (["-s", "abc", "missing", "a.txt"], None, 2, b"a.txt:abc abc\n"),
        (["-m0", "abc", "missing"], None, 1, b""),
        (["-nC1", "HIT"], CONTEXT, 0, b"2-b\n3:HIT\n4-c\n--\n6-e\n7:HIT\n8-f\n"),
        (["-A2", "-m1", "HIT"], CONTEXT, 0, b"HIT\nc\nd\n"),
        (["-nC0", "HIT"], CONTEXT, 0, b"3:HIT\n--\n7:HIT\n"),
        (["--no-group-separator", "-nC1", "HIT"], CONTEXT, 0, b"2-b\n3:HIT\n4-c\n6-e\n7:HIT\n8-f\n"),
        (["--group-separator=***", "-nC1", "HIT"], CONTEXT, 0, b"2-b\n3:HIT\n4-c\n***\n6-e\n7:HIT\n8-f\n"),
        (["-nC1", "HIT", "context-a", "context-b"], None, 0,
         b"context-a-1-one\ncontext-a:2:HIT\n--\ncontext-b:1:HIT\ncontext-b-2-two\n"),
        (["-znb", "alpha"], b"abc\x00alpha\x00alpha\na\x00", 0, b"2:4:alpha\x003:10:alpha\na\x00"),
        (["-zc", "abc"], b"abc\x00abc\x00", 0, b"2\n"),
        (["-nZ", "abc", "a.txt", "b.txt"], None, 0, b"a.txt\x004:abc abc\n"),
        (["-IF", "ERROR", "binary"], None, 1, b""),
        (["-aF", "ERROR", "binary"], None, 0, b"first ERROR\nother\x00ERROR\n"),
        (["-E", "^ERROR$"], b"other\x00ERROR\x00\n", 0, b"", b"binary file matches"),
        (["-F", "ERROR"], BINARY_ACROSS_REFILLS, 0, b"", b"binary file matches"),
        (["-IF", "ERROR"], BINARY_ACROSS_REFILLS, 1, b""),
        (["-Tnb", "abc", "a.txt"], None, 0, b" 4:30:\tabc abc\n"),
        (["-o", "--color=always", "abc"], b"abc abc\n", 0, COLOR + b"\n" + COLOR + b"\n"),
        (["-n", "--color=never", "abc"], DATA, 0, b"4:abc abc\n"),
        (["--directories=skip", "HIT", "tree"], None, 1, b""),
        (["-r", "--include=*.txt", "--exclude-dir=skip", "HIT", "tree"], None, 0,
         b"tree/child/a.txt:HIT\ntree/top.txt:HIT\n"),
        (["-r", "--include=*.txt", "--exclude=top.txt", "HIT", "tree"], None, 0,
         b"tree/child/a.txt:HIT\ntree/skip/c.txt:HIT\n"),
        (["-r", "--exclude-from=exclude", "HIT", "tree"], None, 0,
         b"tree/child/a.txt:HIT\ntree/skip/c.txt:HIT\ntree/top.txt:HIT\n"),
        (["-E", "["], DATA, 2, b"", b"invalid regular expression"),
        (["-G", r"\(x\)\1"], DATA, 2, b"", b"unsupported regular expression"),
        ([], DATA, 2, b"", b"usage: h0-grep"),
        (["--unknown"], DATA, 2, b"", b"unknown option"),
        (["-P", "abc"], DATA, 2, b"", b"PCRE is unavailable"),
    ]
    for case in cases:
        assert_case(executable, cwd, *case)
    print(f"{len(cases)} native regression cases passed")



def check_literal_closing_bracket(executable, cwd):
    # A first list item ] is literal, including after the optional negation.
    cases = [
        (['-E', '[]]'], b']\na\n[]\n', 0, b']\n[]\n'),
        (['-G', '[]]'], b']\na\n[]\n', 0, b']\n[]\n'),
        (['-Eo', '[]a]+'], b']a\nb\n]aa]\n', 0, b']a\n]aa]\n'),
        (['-Go', '[]a]*'], b'a]b\n]]\n', 0, b'a]\n]]\n'),
        (['-Eo', '[^]a]+'], b']ab cb\n]a\nz]\n', 0, b'b cb\nz\n'),
        (['-Go', '[^]]*'], b'a]b\n]]\n', 0, b'a\nb\n'),
        (['-Eo', '[][:digit:]]+'], b'aa]12bb3\n', 0, b']12\n3\n'),
        (['-Go', '[^][:digit:]]*'], b'a]12b3\n', 0, b'a\nb\n'),
        (['-Eo', '[]-a]+'], b']^_`a\nb\n', 0, b']^_`a\n'),
        (['-E', '[]]a+'], b']aa\n]b\n', 0, b']aa\n'),
        (['-Eo', '[^^]+'], b'a^^b\n', 0, b'a\nb\n'),
        (['-Eo', '[^]^]+'], b']a^b\n', 0, b'a\nb\n'),
    ]
    for arguments, data, code, stdout in cases:
        result = invoke(executable, arguments, cwd, data)
        assert (result.returncode, result.stdout, result.stderr) == (code, stdout, b""), (
            arguments, result.returncode, result.stdout, result.stderr, code, stdout
        )
    for pattern in ("[]", "[^]"):
        result = invoke(executable, ["-E", pattern], cwd, b"]a\n")
        assert result.returncode == 2 and result.stdout == b"" and b"invalid regular expression" in result.stderr, result
    print(f"{len(cases)} literal-closing-bracket and 2 invalid-class regressions passed")


def check_record_capacity(executable, cwd):
    cap = 64 * 1024 * 1024
    payload = b"a" * (cap + 1)
    # -Fc uses the ordinary scanner; a plain absent -F pattern uses its fast path.
    # A separator, when present, counts toward the unchanged raw-record limit.
    cases = [
        (["-Fc", "a"], cap - 1, b"", 0, b"1\n"),
        (["-Fc", "a"], cap, b"", 0, b"1\n"),
        (["-Fc", "a"], cap + 1, b"", 2, b""),
        (["-F", "z"], cap, b"", 1, b""),
        (["-F", "z"], cap + 1, b"", 2, b""),
        (["-zFc", "a"], cap, b"", 0, b"1\n"),
        (["-Fc", "a"], cap - 1, b"\n", 0, b"1\n"),
        (["-Fc", "a"], cap, b"\n", 2, b""),
        (["-zFc", "a"], cap - 1, b"\0", 0, b"1\n"),
        (["-zFc", "a"], cap, b"\0", 2, b""),
    ]
    for arguments, length, delimiter, code, stdout in cases:
        result = invoke(executable, arguments, cwd, payload[:length] + delimiter, timeout=30)
        assert (result.returncode, result.stdout) == (code, stdout), (
            arguments, length, delimiter, result.returncode, result.stdout, result.stderr
        )
        if code == 2:
            assert b"cannot read" in result.stderr, (arguments, result.stderr)
        else:
            assert not result.stderr, (arguments, result.stderr)
    if os.name != "nt":
        path = cwd / "capacity-stdin.bin"
        path.write_bytes(payload[:cap])
        with path.open("rb") as source:
            result = subprocess.run([str(executable), "-m1", "-Fc", "a"], stdin=source,
                                    capture_output=True, cwd=cwd, timeout=30)
            assert (result.returncode, result.stdout, result.stderr) == (0, b"1\n", b""), result
            assert source.tell() == cap, "exact-cap EOF lookahead moved seekable stdin"
    print(f"{len(cases)} record-capacity regressions and supported seekable EOF position passed")


def check_input_position(executable, cwd):
    if os.name == "nt":
        return
    with (cwd / "a.txt").open("rb") as source:
        result = subprocess.run(
            [str(executable), "-m1", "-A1", "ERROR"], stdin=source,
            capture_output=True, timeout=8, cwd=cwd,
        )
        assert result.returncode == 0 and result.stdout == b"xx ERROR aa\nok error 12\n", result
        assert source.readline() == b"ok error 12\n", "search left stdin after the trailing context"
    print("Seekable stdin position passed")


def check_symlinks(executable, cwd):
    if os.name == "nt":
        return
    (cwd / "tree" / "link").symlink_to("child", target_is_directory=True)
    result = invoke(executable, ["-r", "HIT", "tree"], cwd, None)
    assert result.returncode == 0 and b"tree/link/" not in result.stdout, result
    result = invoke(executable, ["-R", "HIT", "tree"], cwd, None)
    assert result.returncode == 0 and b"tree/link/a.txt:HIT\n" in result.stdout, result
    (cwd / "tree" / "child" / "up").symlink_to("..", target_is_directory=True)
    result = invoke(executable, ["-R", "HIT", "tree"], cwd, None)
    assert result.returncode == 0 and b"recursive directory loop" in result.stderr, result
    assert b"/up/" not in result.stdout, result
    print("Recursive symlink modes passed")


def differential(executable, reference, cwd):
    rng = random.Random(40)
    corpus = b"\n".join(
        "".join(rng.choice("ABCabc12 _.-") for _ in range(rng.randrange(36))).encode()
        for _ in range(96)
    )
    patterns = [
        ("-F", ""), ("-F", "abc"), ("-F", "."), ("-F", "A "),
        ("-E", r"\babc\b"), ("-E", "[[:alnum:]_-]{3,5}"), ("-E", "a*|bc"),
        ("-E", "[^AC]+"), ("-E", "a{1,3}"), ("-E", "^a|c$"),
        ("-G", r"\(ab\|c\)\{1,2\}"), ("-G", "[[:blank:]]"), ("-G", "a+"),
    ]
    modifiers = [[], ["-o"], ["-in"], ["-ow"], ["-ix"], ["-vnb"], ["-c"], ["-m2", "-C1"], ["-ibno"]]
    for syntax, pattern in patterns:
        for options in modifiers:
            arguments = [syntax, *options, "-e", pattern]
            expected = invoke(reference, arguments, cwd, corpus)
            assert_case(executable, cwd, arguments, corpus, expected.returncode, expected.stdout)
    print(f"{len(patterns) * len(modifiers)} generated GNU grep comparisons passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1] / "build"
    workspace.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="grep-tests-", dir=workspace) as folder:
        root = Path(folder)
        fixtures(root)
        golden(args.executable.resolve(), root)
        check_literal_closing_bracket(args.executable.resolve(), root)
        check_record_capacity(args.executable.resolve(), root)
        check_input_position(args.executable.resolve(), root)
        if args.reference:
            differential(args.executable.resolve(), args.reference.resolve(), root)
        check_symlinks(args.executable.resolve(), root)


if __name__ == "__main__":
    main()
