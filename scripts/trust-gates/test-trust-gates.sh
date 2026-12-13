#!/bin/zsh
# Acceptance tests for the trust gates (issue #48; criteria I24-AC1 to I24-AC11 from their first build).
# Sealed after the red gate: do not edit to fit the implementation.
HERE="${0:A:h}"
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

# Fixture: sample spec with budget and two criteria
cat > "$T/spec.md" <<'MD'
# SPEC: Sample

## Budget

- `test_count_max`: 10
- `runtime_seconds_max`: 5.0

## Acceptance Criteria

- **`I99-AC1`**: Given a, When b, Then c.
- **`I99-AC2`**: Given d, When e, Then f.
MD

# I24-AC1: test-budget.py passes at count<=max and fails at count>max
if [ -x "$HERE/test-budget.py" ] && \
   python3 "$HERE/test-budget.py" --spec "$T/spec.md" --count 10 --seconds 4.9 >/dev/null 2>&1; then
  out=$(python3 "$HERE/test-budget.py" --spec "$T/spec.md" --count 11 --seconds 4.9 2>&1)
  rc=$?
  if [ "$rc" -eq 1 ]; then
    ok "I24-AC1_test_budget_count"
  else
    bad "I24-AC1_test_budget_count" "expected exit 1 on count=11, got $rc ($out)"
  fi
else
  bad "I24-AC1_test_budget_count" "test-budget.py missing or failed on count=10, seconds=4.9"
fi

# I24-AC9: test-budget.py fails when runtime_seconds_max is exceeded even if count <= max
if [ -x "$HERE/test-budget.py" ]; then
  out=$(python3 "$HERE/test-budget.py" --spec "$T/spec.md" --count 5 --seconds 5.1 2>&1)
  rc=$?
  if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -qF "runtime_seconds_max"; then
    ok "I24-AC9_test_budget_runtime"
  else
    bad "I24-AC9_test_budget_runtime" "expected exit 1 naming runtime_seconds_max, got rc=$rc ($out)"
  fi
else
  bad "I24-AC9_test_budget_runtime" "test-budget.py missing"
fi

# I24-AC2: check-evidence.py fails when a spec criterion is missing from evidence
cat > "$T/ev-missing.md" <<'MD'
# Evidence

## Table

| Criterion | Failed before | Passes now | Caught its fault |
|-----------|---------------|------------|------------------|
| `I99-AC1` | yes | yes | yes |
MD

if [ -x "$HERE/check-evidence.py" ]; then
  out=$(python3 "$HERE/check-evidence.py" --spec "$T/spec.md" --evidence "$T/ev-missing.md" 2>&1)
  rc=$?
  if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -qF "I99-AC2"; then
    ok "I24-AC2_evidence_missing_criterion"
  else
    bad "I24-AC2_evidence_missing_criterion" "expected exit 1 naming I99-AC2, got rc=$rc ($out)"
  fi
else
  bad "I24-AC2_evidence_missing_criterion" "check-evidence.py missing"
fi

# I24-AC3: check-evidence.py fails when Caught its fault is no and not in Not Proven
cat > "$T/ev-no-fault.md" <<'MD'
# Evidence

## Table

| Criterion | Failed before | Passes now | Caught its fault |
|-----------|---------------|------------|------------------|
| `I99-AC1` | yes | yes | no |
| `I99-AC2` | yes | yes | yes |
MD

if [ -x "$HERE/check-evidence.py" ]; then
  out=$(python3 "$HERE/check-evidence.py" --spec "$T/spec.md" --evidence "$T/ev-no-fault.md" 2>&1)
  rc=$?
  if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -qF "I99-AC1"; then
    ok "I24-AC3_evidence_uncaught_fault"
  else
    bad "I24-AC3_evidence_uncaught_fault" "expected exit 1 naming I99-AC1, got rc=$rc ($out)"
  fi
else
  bad "I24-AC3_evidence_uncaught_fault" "check-evidence.py missing"
fi

# I24-AC4: check-evidence.py catches sealed test edits after red commit
cat > "$T/ev-ok.md" <<'MD'
# Evidence

## Table

| Criterion | Failed before | Passes now | Caught its fault |
|-----------|---------------|------------|------------------|
| `I99-AC1` | yes | yes | yes |
| `I99-AC2` | yes | yes | yes |
MD

REPO="$T/repo"
mkdir -p "$REPO/tests"
git -C "$REPO" init -q
git -C "$REPO" config user.name "Test"
git -C "$REPO" config user.email "test@example.com"
print "def test_a(): assert False" > "$REPO/tests/test_a.py"
git -C "$REPO" add tests/test_a.py
git -C "$REPO" -c commit.gpgsign=false commit -q -m "red"
RED_SHA=$(git -C "$REPO" rev-parse HEAD)
print "def test_a(): assert True" > "$REPO/tests/test_a.py"
git -C "$REPO" add tests/test_a.py
git -C "$REPO" -c commit.gpgsign=false commit -q -m "sneaky test edit"

if [ -x "$HERE/check-evidence.py" ]; then
  out=$(python3 "$HERE/check-evidence.py" --spec "$T/spec.md" --evidence "$T/ev-ok.md" --repo "$REPO" --red-commit "$RED_SHA" --test-dir tests 2>&1)
  rc=$?
  if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -qF "tests/test_a.py"; then
    ok "I24-AC4_seal_broken"
  else
    bad "I24-AC4_seal_broken" "expected exit 1 naming tests/test_a.py, got rc=$rc ($out)"
  fi
else
  bad "I24-AC4_seal_broken" "check-evidence.py missing"
fi

# I24-AC5: blind-review-guard.py denies Read of docs/evidence/...
if [ -x "$HERE/blind-review-guard.py" ]; then
  dec=$(jq -n '{tool_name:"Read",tool_input:{file_path:"docs/evidence/EVIDENCE__m100.md"}}' | TRUST_GATE_ROLE=blind-reviewer python3 "$HERE/blind-review-guard.py" 2>/dev/null | jq -r '.hookSpecificOutput.permissionDecision // "pass"' 2>/dev/null)
  if [ "$dec" = "deny" ]; then
    ok "I24-AC5_blind_reviewer_denies_evidence_read"
  else
    bad "I24-AC5_blind_reviewer_denies_evidence_read" "expected deny, got $dec"
  fi
else
  bad "I24-AC5_blind_reviewer_denies_evidence_read" "blind-review-guard.py missing"
fi

# I24-AC6: blind-review-guard.py allows Read of spec and Bash git diff
if [ -x "$HERE/blind-review-guard.py" ]; then
  dec1=$(jq -n '{tool_name:"Read",tool_input:{file_path:"docs/specs/SPEC__100.md"}}' | TRUST_GATE_ROLE=blind-reviewer python3 "$HERE/blind-review-guard.py" 2>/dev/null | jq -r '.hookSpecificOutput.permissionDecision // "pass"' 2>/dev/null)
  [ -z "$dec1" ] && dec1="pass"
  dec2=$(jq -n '{tool_name:"Bash",tool_input:{command:"git diff main..HEAD"}}' | TRUST_GATE_ROLE=blind-reviewer python3 "$HERE/blind-review-guard.py" 2>/dev/null | jq -r '.hookSpecificOutput.permissionDecision // "pass"' 2>/dev/null)
  [ -z "$dec2" ] && dec2="pass"
  if [ "$dec1" = "pass" ] && [ "$dec2" = "pass" ]; then
    ok "I24-AC6_blind_reviewer_allows_spec_and_diff"
  else
    bad "I24-AC6_blind_reviewer_allows_spec_and_diff" "expected pass/pass, got $dec1/$dec2"
  fi
else
  bad "I24-AC6_blind_reviewer_allows_spec_and_diff" "blind-review-guard.py missing"
fi

# I24-AC10: blind-review-guard.py denies Bash cat docs/evidence/...
if [ -x "$HERE/blind-review-guard.py" ]; then
  dec=$(jq -n '{tool_name:"Bash",tool_input:{command:"cat docs/evidence/EVIDENCE__m100.md"}}' | TRUST_GATE_ROLE=blind-reviewer python3 "$HERE/blind-review-guard.py" 2>/dev/null | jq -r '.hookSpecificOutput.permissionDecision // "pass"' 2>/dev/null)
  if [ "$dec" = "deny" ]; then
    ok "I24-AC10_blind_reviewer_denies_bash_cat"
  else
    bad "I24-AC10_blind_reviewer_denies_bash_cat" "expected deny, got $dec"
  fi
else
  bad "I24-AC10_blind_reviewer_denies_bash_cat" "blind-review-guard.py missing"
fi

# I24-AC11: blind-review-guard.py denies git show HEAD:docs/evidence/...
if [ -x "$HERE/blind-review-guard.py" ]; then
  dec=$(jq -n '{tool_name:"Bash",tool_input:{command:"git show HEAD:docs/evidence/EVIDENCE__m100.md"}}' | TRUST_GATE_ROLE=blind-reviewer python3 "$HERE/blind-review-guard.py" 2>/dev/null | jq -r '.hookSpecificOutput.permissionDecision // "pass"' 2>/dev/null)
  if [ "$dec" = "deny" ]; then
    ok "I24-AC11_blind_reviewer_denies_git_show_evidence"
  else
    bad "I24-AC11_blind_reviewer_denies_git_show_evidence" "expected deny, got $dec"
  fi
else
  bad "I24-AC11_blind_reviewer_denies_git_show_evidence" "blind-review-guard.py missing"
fi

# I24-AC7: retry-gate.py exits 3 on first fail (retry), 1 on second fail (escalate)
SDIR="$T/state"
if [ -x "$HERE/retry-gate.py" ]; then
  TRUST_GATE_STATE_DIR="$SDIR" python3 "$HERE/retry-gate.py" --key k1 -- false >/dev/null 2>&1
  rc1=$?
  TRUST_GATE_STATE_DIR="$SDIR" python3 "$HERE/retry-gate.py" --key k1 -- false >/dev/null 2>&1
  rc2=$?
  if [ "$rc1" -eq 3 ] && [ "$rc2" -eq 1 ] && \
     grep -qF '"retry"' "$SDIR/retries.jsonl" 2>/dev/null && \
     grep -qF '"escalate"' "$SDIR/retries.jsonl" 2>/dev/null; then
    ok "I24-AC7_retry_then_escalate"
  else
    bad "I24-AC7_retry_then_escalate" "expected rc1=3, rc2=1 with retry+escalate in retries.jsonl, got rc1=$rc1 rc2=$rc2"
  fi
else
  bad "I24-AC7_retry_then_escalate" "retry-gate.py missing"
fi

# I24-AC8: retry-gate.py clears state on pass and logs pass
if [ -x "$HERE/retry-gate.py" ]; then
  TRUST_GATE_STATE_DIR="$SDIR" python3 "$HERE/retry-gate.py" --key k2 -- false >/dev/null 2>&1
  TRUST_GATE_STATE_DIR="$SDIR" python3 "$HERE/retry-gate.py" --key k2 -- true >/dev/null 2>&1
  rc_pass=$?
  if [ "$rc_pass" -eq 0 ] && grep -qF '"pass"' "$SDIR/retries.jsonl" 2>/dev/null && \
     ! grep -qF '"k2"' "$SDIR/state.json" 2>/dev/null; then
    ok "I24-AC8_pass_clears_state"
  else
    bad "I24-AC8_pass_clears_state" "expected rc=0, pass logged, and k2 cleared from state.json (rc=$rc_pass)"
  fi
else
  bad "I24-AC8_pass_clears_state" "retry-gate.py missing"
fi

print "trust-gates tests: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
