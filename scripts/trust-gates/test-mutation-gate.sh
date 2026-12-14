#!/bin/zsh
# Acceptance tests for the mutation gate (issue #90; criteria I90-AC1 to I90-AC3).
# Sealed after the red gate: do not edit to fit the implementation.
HERE="${0:A:h}"
GATE="$HERE/mutation-gate.py"
VENV_PY="$HERE/.venv-mutation/bin/python"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
pass=0
fail=0

ok() {
  local name="$1"
  pass=$((pass + 1))
  print "PASS  $name"
}

bad() {
  local name="$1" msg="$2"
  fail=$((fail + 1))
  print "FAIL  $name :: $msg"
}

# Fixture: a tiny Python module with one covered branch and one uncovered branch,
# plus a pytest suite that catches the first and misses the second.
mkdir -p "$T/pkg" "$T/tests"
cat > "$T/pkg/calc.py" <<'PY'
def add(a, b):
    return a + b


def unused_flag(x):
    if x > 10:
        return 1
    return 0
PY

cat > "$T/tests/test_calc.py" <<'PY'
from pkg.calc import add

def test_add():
    assert add(2, 3) == 5
PY

cat > "$T/evidence.md" <<'MD'
# Evidence: Fixture

## Not Proven

- **`A`**: `Existing Item` -- kept intact.
MD

# I90-AC1: Rule A -- runs mutmut==3.10.0 over target files and prints killed/total share
if [ -x "$GATE" ] && [ -x "$VENV_PY" ]; then
  out=$(PYTHONPATH="$T" "$VENV_PY" "$GATE" \
    --targets "$T/pkg/calc.py" \
    --test-cmd "$VENV_PY -m pytest -q $T/tests/test_calc.py" \
    --work-dir "$T/work" \
    --evidence "$T/evidence.md" 2>&1)
  rc=$?
  if [ "$rc" -eq 0 ] && printf '%s' "$out" | grep -qE "killed [0-9]+/[0-9]+ \([0-9]+(\.[0-9]+)?%\)"; then
    ok "I90-AC1_mutation_score_printed"
  else
    bad "I90-AC1_mutation_score_printed" "expected rc=0 and killed X/Y (Z%), got rc=$rc ($out)"
  fi
else
  bad "I90-AC1_mutation_score_printed" "mutation-gate.py or .venv-mutation missing"
fi

# I90-AC2: Rule B -- survivors are listed under ## Not Proven with file and line number
if [ -f "$T/evidence.md" ] && \
   grep -qF "Existing Item" "$T/evidence.md" && \
   grep -qE "calc\.py:[0-9]+" "$T/evidence.md"; then
  ok "I90-AC2_survivors_listed_in_not_proven"
else
  bad "I90-AC2_survivors_listed_in_not_proven" "expected survivor file:line under ## Not Proven in evidence.md"
fi

# I90-AC3: Rule C -- runtime is recorded and mutmut==3.10.0 is pinned
if [ -f "$HERE/requirements-mutation.txt" ] && \
   grep -qF "mutmut==3.10.0" "$HERE/requirements-mutation.txt" && \
   [ -n "${out:-}" ] && printf '%s' "$out" | grep -qE "runtime: [0-9]+\.[0-9]+s" && \
   grep -qE "runtime: [0-9]+\.[0-9]+s" "$T/evidence.md"; then
  ok "I90-AC3_runtime_recorded_and_mutmut_pinned"
else
  bad "I90-AC3_runtime_recorded_and_mutmut_pinned" "expected mutmut==3.10.0 pinned and runtime recorded in stdout and evidence"
fi

print "mutation-gate tests: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
