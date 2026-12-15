#!/usr/bin/env bash
# test-proof-links.sh -- Tests for scripts/trust-gates/check-proof-links.py (issues #100 and #70).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CHECKER="$REPO_ROOT/scripts/trust-gates/check-proof-links.py"
TMP_DIR="$(mktemp -d "$REPO_ROOT/scripts/trust-gates/.test-proof-links.XXXXXX")"
trap 'rm -rf "$TMP_DIR"' EXIT

pass=0
fail=0

assert_exit() {
  local expected="$1" label="$2"
  shift 2
  set +e
  out="$("$@" 2>&1)"
  rc=$?
  set -e
  if [ "$rc" -eq "$expected" ]; then
    echo "PASS: $label"
    pass=$((pass + 1))
  else
    echo "FAIL: $label (expected exit $expected, got $rc)"
    echo "  output: $out"
    fail=$((fail + 1))
  fi
}

make_fixture() {
  local dir="$1" audit_proof="$2" ev_row="$3"
  mkdir -p "$dir/docs/evidence" "$dir/docs/specs" "$dir/backend/tests/acceptance"
  cat > "$dir/docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md" <<'MD'
# How Each Criterion Is Proven

## Why The Audit's Raw Runs Are Not Linked

Private.
MD
  cat > "$dir/docs/specs/SPEC__test.md" <<'MD'
# Spec
- **`I1-AC1`** -- criterion
MD
  cat > "$dir/backend/tests/acceptance/test_i1.py" <<'PY'
def test_i1_ac1():
    assert True
PY
  cat > "$dir/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md" <<MD
# Audit

| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-a"></a>\`A\` | **Finding A** -- text | shown | dec | $audit_proof |
MD
  cat > "$dir/docs/evidence/EVIDENCE__ca-wp-to-django--module-1--2026-12-14.md" <<MD
# Evidence

| Criterion | Failed before | Passes now | Caught its fault | Test |
|---|---|---|---|---|
$ev_row
MD
}

# T1: Unlinked audit row fails
make_fixture "$TMP_DIR/t1" "run 1 N01" '| [`I1-AC1`](../specs/SPEC__test.md#L2) | yes | yes | yes | [`test_i1_ac1`](../../backend/tests/acceptance/test_i1.py#L1) |'
assert_exit 1 "T1 unlinked audit row fails" python3 "$CHECKER" --repo "$TMP_DIR/t1"

# T2: Unlinked evidence row fails
make_fixture "$TMP_DIR/t2" "[spec](specs/SPEC__test.md#L2)" '| `I1-AC1` | yes | yes | yes | none |'
assert_exit 1 "T2 unlinked evidence row fails" python3 "$CHECKER" --repo "$TMP_DIR/t2"

# T3: Broken target link fails
make_fixture "$TMP_DIR/t3" "[missing](specs/DOES_NOT_EXIST.md#L1)" '| [`I1-AC1`](../specs/SPEC__test.md#L2) | yes | yes | yes | [`test_i1_ac1`](../../backend/tests/acceptance/test_i1.py#L1) |'
assert_exit 1 "T3 broken target link fails" python3 "$CHECKER" --repo "$TMP_DIR/t3"

# T4: Valid private-records line passes audit check
make_fixture "$TMP_DIR/t4" "run 1 N01; private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked))" '| [`I1-AC1`](../specs/SPEC__test.md#L2) | yes | yes | yes | [`test_i1_ac1`](../../backend/tests/acceptance/test_i1.py#L1) |'
assert_exit 0 "T4 private-records phrase + linked evidence passes" python3 "$CHECKER" --repo "$TMP_DIR/t4"

# T5: Live repo check (fails RED before links are added, passes GREEN after)
assert_exit 0 "T5 live repo proof links pass" python3 "$CHECKER" --repo "$REPO_ROOT"

echo ""
echo "Summary: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
