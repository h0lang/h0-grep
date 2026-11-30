#!/usr/bin/env bash
set -euo pipefail
BIN="${1:-./h0-grep}"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

cat > "$tmp/log.txt" <<'EOF'
alpha line 1
beta ERROR timeout 2
gamma ok 3
delta ERROR disk 4
epsilon ok 5
EOF

for pat in "ERROR" "ok" "alpha"; do
  h0_out=$("$BIN" -Fn "$pat" "$tmp/log.txt")
  gr_out=$(grep -Fn "$pat" "$tmp/log.txt")
  if [ "$h0_out" != "$gr_out" ]; then
    echo "FAIL [$pat]: h0=$h0_out vs grep=$gr_out" >&2
    exit 1
  fi
  echo "  [PASS] -Fn '$pat' matches GNU grep byte-for-byte"
done

if "$BIN" -Fn "NO_SUCH_TOKEN" "$tmp/log.txt" >/dev/null; then
  echo "FAIL: expected exit 1 on no match" >&2
  exit 1
fi
echo "  [PASS] no-match returns exit 1"
echo "ALL h0-grep EQUIVALENCE TESTS PASSED!"
