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

# I52-AC1 to I52-AC5: check-docstrings.py (issue #52)
DOC_GATE="$HERE/check-docstrings.py"
setup_doc_repo() {
  local d="$1"
  mkdir -p "$d/backend/app" "$d/docs"
  cat > "$d/docs/SPEC.md" <<'EOF'
# Spec

## Real Section
EOF
}

# I52-AC1: missing docstring
if [ -x "$DOC_GATE" ]; then
  D1="$T/doc1"; setup_doc_repo "$D1"
  cat > "$D1/backend/app/mod.py" <<'EOF'
def no_doc():
    return 1
EOF
  out=$(python3 "$DOC_GATE" --root "$D1" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "backend/app/mod.py:1:" && printf '%s' "$out" | grep -qF "no_doc"; then
    ok "I52-AC1_missing_docstring"
  else
    bad "I52-AC1_missing_docstring" "expected rc!=0 naming backend/app/mod.py:1: and no_doc, got rc=$rc ($out)"
  fi
else
  bad "I52-AC1_missing_docstring" "check-docstrings.py missing"
fi

# I52-AC2: docstring without See: line
if [ -x "$DOC_GATE" ]; then
  D2="$T/doc2"; setup_doc_repo "$D2"
  cat > "$D2/backend/app/mod.py" <<'EOF'
"""Module doc.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
"""


def no_see():
    """Has a docstring without a link."""
    return 1
EOF
  out=$(python3 "$DOC_GATE" --root "$D2" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "backend/app/mod.py:7:" && printf '%s' "$out" | grep -qF "no_see"; then
    ok "I52-AC2_missing_see_line"
  else
    bad "I52-AC2_missing_see_line" "expected rc!=0 naming backend/app/mod.py:7: and no_see, got rc=$rc ($out)"
  fi
else
  bad "I52-AC2_missing_see_line" "check-docstrings.py missing"
fi

# I52-AC3: See: URL outside this repository
if [ -x "$DOC_GATE" ]; then
  D3="$T/doc3"; setup_doc_repo "$D3"
  cat > "$D3/backend/app/mod.py" <<'EOF'
"""Module doc.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
"""


def ext_url():
    """Links outside repo.

    See: https://example.com/docs#real-section
    """
    return 1
EOF
  out=$(python3 "$DOC_GATE" --root "$D3" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "backend/app/mod.py:7:" && printf '%s' "$out" | grep -qF "ext_url"; then
    ok "I52-AC3_external_url"
  else
    bad "I52-AC3_external_url" "expected rc!=0 naming backend/app/mod.py:7: and ext_url, got rc=$rc ($out)"
  fi
else
  bad "I52-AC3_external_url" "check-docstrings.py missing"
fi

# I52-AC4: See: anchor does not exist in target file
if [ -x "$DOC_GATE" ]; then
  D4="$T/doc4"; setup_doc_repo "$D4"
  cat > "$D4/backend/app/mod.py" <<'EOF'
"""Module doc.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
"""


def bad_anchor():
    """Links missing anchor.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#no-such-heading
    """
    return 1
EOF
  out=$(python3 "$DOC_GATE" --root "$D4" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "backend/app/mod.py:7:" && printf '%s' "$out" | grep -qF "bad_anchor"; then
    ok "I52-AC4_missing_anchor"
  else
    bad "I52-AC4_missing_anchor" "expected rc!=0 naming backend/app/mod.py:7: and bad_anchor, got rc=$rc ($out)"
  fi
else
  bad "I52-AC4_missing_anchor" "check-docstrings.py missing"
fi

# I52-AC5: class method missing See: line (and valid repo passes)
if [ -x "$DOC_GATE" ]; then
  D5="$T/doc5"; setup_doc_repo "$D5"
  cat > "$D5/backend/app/mod.py" <<'EOF'
"""Module doc.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
"""


class Box:
    """Box class.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
    """

    def hidden_method(self):
        """Missing See line."""
        return 1
EOF
  out=$(python3 "$DOC_GATE" --root "$D5" 2>&1); rc=$?
  D6="$T/doc6"; setup_doc_repo "$D6"
  cat > "$D6/backend/app/mod.py" <<'EOF'
"""Module doc.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
"""


class Box:
    """Box class.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
    """

    def ok_method(self):
        """Valid method.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
        """
        return 1
EOF
  out_ok=$(python3 "$DOC_GATE" --root "$D6" 2>&1); rc_ok=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "backend/app/mod.py:13:" && printf '%s' "$out" | grep -qF "hidden_method" && [ "$rc_ok" -eq 0 ]; then
    ok "I52-AC5_method_missed"
  else
    bad "I52-AC5_method_missed" "expected rc!=0 naming hidden_method and rc_ok=0, got rc=$rc ($out) rc_ok=$rc_ok ($out_ok)"
  fi
else
  bad "I52-AC5_method_missed" "check-docstrings.py missing"
fi

# I49-AC1 to I49-AC7: check-specs.py and blind-first-reader.py (issue #49)
SPEC_GATE="$HERE/check-specs.py"
BLIND_READER="$HERE/blind-first-reader.py"
setup_spec_repo() {
  local d="$1"
  mkdir -p "$d/docs/specs" "$d/docs/logs"
  cat > "$d/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md" <<'EOF'
# Audit

## Findings

| `BB` | **Destination Defaults** -- detail | shown | rule | run 5 F46 to F49; run 6 F25, F31 |
EOF
  cat > "$d/docs/logs/LOG__ca-wp-to-django--decisions.md" <<'EOF'
# Decisions

## D1. First Decision
- **What:** one rule.
- **Proof:** [issue #1](https://github.com/flavioespinoza/ca-wp-to-django/issues/1).
EOF
}

# I49-AC1: missing Prior proof field in criterion
if [ -x "$SPEC_GATE" ]; then
  S1="$T/spec1"; setup_spec_repo "$S1"
  cat > "$S1/docs/specs/SPEC__ca-wp-to-django--module--900-test.md" <<'EOF'
# SPEC: Module -- 900 Test

## Acceptance Criteria

- **`I99-AC1`**: Given x, When y, Then z. Planted fault: fails.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S1" --spec docs/specs/SPEC__ca-wp-to-django--module--900-test.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "I99-AC1"; then
    ok "I49-AC1_spec_missing_criterion_fields"
  else
    bad "I49-AC1_spec_missing_criterion_fields" "expected rc!=0 naming I99-AC1, got rc=$rc ($out)"
  fi
else
  bad "I49-AC1_spec_missing_criterion_fields" "check-specs.py missing"
fi

# I49-AC2: Prior proof id list not in audit
if [ -x "$SPEC_GATE" ]; then
  S2="$T/spec2"; setup_spec_repo "$S2"
  cat > "$S2/docs/specs/SPEC__ca-wp-to-django--module--900-test.md" <<'EOF'
# SPEC: Module -- 900 Test

## Acceptance Criteria

- **`I99-AC2`**: Given x, When y, Then z. Planted fault: fails. Prior proof: finding `BB` (run 99 Z99).
EOF
  out=$(python3 "$SPEC_GATE" --root "$S2" --spec docs/specs/SPEC__ca-wp-to-django--module--900-test.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "run 99 Z99"; then
    ok "I49-AC2_spec_prior_proof_mismatch"
  else
    bad "I49-AC2_spec_prior_proof_mismatch" "expected rc!=0 naming run 99 Z99, got rc=$rc ($out)"
  fi
else
  bad "I49-AC2_spec_prior_proof_mismatch" "check-specs.py missing"
fi

# I49-AC3: broken link label or missing anchor
if [ -x "$SPEC_GATE" ]; then
  S3="$T/spec3"; setup_spec_repo "$S3"
  cat > "$S3/docs/specs/SPEC__ca-wp-to-django--module--900-test.md" <<'EOF'
# SPEC: Module -- 900 Test

See [D1][d1] and [missing][no-def].

[d1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#no-such-anchor

## Acceptance Criteria

- **`I99-AC3`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S3" --spec docs/specs/SPEC__ca-wp-to-django--module--900-test.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "no-def" && printf '%s' "$out" | grep -qF "no-such-anchor"; then
    ok "I49-AC3_spec_broken_link_or_anchor"
  else
    bad "I49-AC3_spec_broken_link_or_anchor" "expected rc!=0 naming no-def and no-such-anchor, got rc=$rc ($out)"
  fi
else
  bad "I49-AC3_spec_broken_link_or_anchor" "check-specs.py missing"
fi

# I49-AC4: em dash in spec
if [ -x "$SPEC_GATE" ]; then
  S4="$T/spec4"; setup_spec_repo "$S4"
  python3 -c 'import pathlib; p=pathlib.Path("'"$S4"'/docs/specs/SPEC__ca-wp-to-django--module--900-test.md"); p.write_text("# SPEC: Module -- 900 Test\n\nBad \u2014 dash.\n\n## Acceptance Criteria\n\n- **`I99-AC4`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.\n", encoding="utf-8")'
  out=$(python3 "$SPEC_GATE" --root "$S4" --spec docs/specs/SPEC__ca-wp-to-django--module--900-test.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qiF "em dash"; then
    ok "I49-AC4_spec_em_dash"
  else
    bad "I49-AC4_spec_em_dash" "expected rc!=0 naming em dash, got rc=$rc ($out)"
  fi
else
  bad "I49-AC4_spec_em_dash" "check-specs.py missing"
fi

# I49-AC5: unverified lead attribution
if [ -x "$SPEC_GATE" ]; then
  S5="$T/spec5"; setup_spec_repo "$S5"
  cat > "$S5/docs/specs/SPEC__ca-wp-to-django--module--900-test.md" <<'EOF'
# SPEC: Module -- 900 Test

The lead said use HS256 instead of RS256.

## Acceptance Criteria

- **`I99-AC5`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S5" --spec docs/specs/SPEC__ca-wp-to-django--module--900-test.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qiF "lead"; then
    ok "I49-AC5_spec_unverified_lead_quote"
  else
    bad "I49-AC5_spec_unverified_lead_quote" "expected rc!=0 naming unverified lead attribution, got rc=$rc ($out)"
  fi
else
  bad "I49-AC5_spec_unverified_lead_quote" "check-specs.py missing"
fi

# I49-AC6: cross-spec conflict with earlier sealed criterion
if [ -x "$SPEC_GATE" ]; then
  S6="$T/spec6"; setup_spec_repo "$S6"
  cat > "$S6/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md" <<'EOF'
# SPEC: Module -- 400 SCSS

## Acceptance Criteria

- **`I31-AC8`**: Given the compiled stylesheet, When its classes are listed, Then every class appears in the New class column of the Class Map, and no class outside it appears. Planted fault: extra class. Prior proof: none.
EOF
  cat > "$S6/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md" <<'EOF'
# SPEC: Module -- 420 BrandList

### Classes This Module Adds

| Class | Partial |
|-------|---------|
| `.brand-list__controls` | `components/_brand-list` |

## Acceptance Criteria

- **`I29-AC1`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S6" --spec docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "I31-AC8"; then
    ok "I49-AC6_cross_spec_conflict"
  else
    bad "I49-AC6_cross_spec_conflict" "expected rc!=0 naming I31-AC8 conflict, got rc=$rc ($out)"
  fi
else
  bad "I49-AC6_cross_spec_conflict" "check-specs.py missing"
fi

# I49-AC7: blind-first-reader.py includes issue, spec, diff, excludes docs/evidence/
if [ -x "$BLIND_READER" ]; then
  BREPO="$T/brepo"; mkdir -p "$BREPO/docs/specs" "$BREPO/docs/evidence" "$BREPO/backend"
  git -C "$BREPO" init -q
  git -C "$BREPO" config user.email "test@example.com"
  git -C "$BREPO" config user.name "Test"
  cat > "$BREPO/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md" <<'EOF'
# SPEC: Module -- 100

## Acceptance Criteria

- **`I19-AC1`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  echo "x = 1" > "$BREPO/backend/app.py"
  git -C "$BREPO" add . && git -C "$BREPO" commit -q -m "base"
  git -C "$BREPO" branch -M main
  git -C "$BREPO" checkout -q -b issue-10-work
  echo "x = 2" > "$BREPO/backend/app.py"
  echo "SECRET EVIDENCE" > "$BREPO/docs/evidence/EVIDENCE__m100.md"
  git -C "$BREPO" add . && git -C "$BREPO" commit -q -m "change"
  echo "# Issue 10" > "$T/issue10.md"
  BWS="$T/bws"; BREP="$T/brep.md"
  python3 "$BLIND_READER" --repo "$BREPO" --base main --spec docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md --issue-file "$T/issue10.md" --worktree-out "$BWS" --out "$BREP" >/dev/null 2>&1
  rc=$?
  if [ "$rc" -eq 0 ] && [ -f "$BWS/ISSUE.md" ] && [ -f "$BWS/DIFF.patch" ] && \
     [ -f "$BWS/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md" ] && \
     [ ! -e "$BWS/docs/evidence/EVIDENCE__m100.md" ] && \
     grep -qF "## Findings" "$BREP" 2>/dev/null; then
    ok "I49-AC7_blind_first_reader_excludes_evidence"
  else
    bad "I49-AC7_blind_first_reader_excludes_evidence" "expected rc=0, ISSUE+SPEC+DIFF present, evidence excluded, Findings written (rc=$rc)"
  fi
else
  bad "I49-AC7_blind_first_reader_excludes_evidence" "blind-first-reader.py missing"
fi

# I49-AC8: general cross-spec check catches arbitrary forbidden-element conflict (not hard-coded)
if [ -x "$SPEC_GATE" ]; then
  S8="$T/spec8"; setup_spec_repo "$S8"
  cat > "$S8/docs/specs/SPEC__ca-wp-to-django--module--410-pages.md" <<'EOF'
# SPEC: Module -- 410 Pages

## Acceptance Criteria

- **`I98-AC1`**: Given any page, When its HTML is read, Then it MUST hold no `iframe` element. Planted fault: an iframe is added. Prior proof: none.
EOF
  cat > "$S8/docs/specs/SPEC__ca-wp-to-django--module--430-widget.md" <<'EOF'
# SPEC: Module -- 430 Widget

## Design

The template embeds an `<iframe>` on every page.

## Acceptance Criteria

- **`I99-AC1`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S8" --spec docs/specs/SPEC__ca-wp-to-django--module--430-widget.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "I98-AC1"; then
    ok "I49-AC8_general_cross_spec_check"
  else
    bad "I49-AC8_general_cross_spec_check" "expected rc!=0 naming I98-AC1, got rc=$rc ($out)"
  fi
else
  bad "I49-AC8_general_cross_spec_check" "check-specs.py missing"
fi

# I49-AC9: blind-first-reader.py runs a model in clean worktree, writes local file, and has no --post
if [ -x "$BLIND_READER" ]; then
  BREPO2="$T/brepo2"; mkdir -p "$BREPO2/docs/specs" "$BREPO2/docs/evidence" "$BREPO2/backend"
  git -C "$BREPO2" init -q
  git -C "$BREPO2" config user.email "test@example.com"
  git -C "$BREPO2" config user.name "Test"
  cat > "$BREPO2/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md" <<'EOF'
# SPEC: Module -- 100

## Acceptance Criteria

- **`I19-AC1`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  echo "x = 1" > "$BREPO2/backend/app.py"
  git -C "$BREPO2" add . && git -C "$BREPO2" commit -q -m "base"
  git -C "$BREPO2" branch -M main
  git -C "$BREPO2" checkout -q -b issue-10-work
  echo "x = 2" > "$BREPO2/backend/app.py"
  echo "SECRET" > "$BREPO2/docs/evidence/EVIDENCE__m100.md"
  git -C "$BREPO2" add . && git -C "$BREPO2" commit -q -m "change"
  echo "# Issue 10" > "$T/issue10b.md"
  cat > "$T/mock-model.sh" <<'EOF'
#!/usr/bin/env sh
[ -f "ISSUE.md" ] && [ -f "DIFF.patch" ] && [ ! -e "docs/evidence/EVIDENCE__m100.md" ] || exit 2
echo "MODEL FINDING: reviewed diff cleanly"
EOF
  chmod +x "$T/mock-model.sh"
  BWS2="$T/bws2"; BREP2="$T/brep2.md"
  python3 "$BLIND_READER" --repo "$BREPO2" --base main --spec docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md --issue-file "$T/issue10b.md" --worktree-out "$BWS2" --out "$BREP2" --model-cmd "$T/mock-model.sh" >/dev/null 2>&1
  rc_model=$?
  python3 "$BLIND_READER" --repo "$BREPO2" --base main --spec docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md --issue-file "$T/issue10b.md" --post >/dev/null 2>&1
  rc_post=$?
  if [ "$rc_model" -eq 0 ] && [ "$rc_post" -ne 0 ] && grep -qF "MODEL FINDING: reviewed diff cleanly" "$BREP2" 2>/dev/null; then
    ok "I49-AC9_blind_reader_runs_model_and_no_post"
  else
    bad "I49-AC9_blind_reader_runs_model_and_no_post" "expected rc_model=0 with model finding and rc_post!=0, got rc_model=$rc_model rc_post=$rc_post"
  fi
else
  bad "I49-AC9_blind_reader_runs_model_and_no_post" "blind-first-reader.py missing"
fi

# I49-AC10: reference link whose text is only a code span counts as used
if [ -x "$SPEC_GATE" ]; then
  S10="$T/spec10"; setup_spec_repo "$S10"
  cat > "$S10/docs/specs/SPEC__ca-wp-to-django--module--900-test.md" <<'EOF'
# SPEC: Module -- 900 Test

See item [`C`][f-c] in [D1][d1].

## Acceptance Criteria

- **`I99-AC1`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.

[f-c]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#findings
[d1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d1-first-decision
EOF
  out=$(python3 "$SPEC_GATE" --root "$S10" --spec docs/specs/SPEC__ca-wp-to-django--module--900-test.md 2>&1); rc=$?
  if [ "$rc" -eq 0 ]; then
    ok "I49-AC10_code_span_reference_link"
  else
    bad "I49-AC10_code_span_reference_link" "expected rc=0 for [\`C\`][f-c], got rc=$rc ($out)"
  fi
else
  bad "I49-AC10_code_span_reference_link" "check-specs.py missing"
fi

# I49-AC11: blind-first-reader.py fails closed when default/env model binary is missing
if [ -x "$BLIND_READER" ]; then
  BREPO3="$T/brepo3"; mkdir -p "$BREPO3/docs/specs" "$BREPO3/backend"
  git -C "$BREPO3" init -q
  git -C "$BREPO3" config user.email "test@example.com"
  git -C "$BREPO3" config user.name "Test"
  cat > "$BREPO3/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md" <<'EOF'
# SPEC: Module -- 100

## Acceptance Criteria

- **`I19-AC1`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  echo "x = 1" > "$BREPO3/backend/app.py"
  git -C "$BREPO3" add . && git -C "$BREPO3" commit -q -m "base"
  git -C "$BREPO3" branch -M main
  git -C "$BREPO3" checkout -q -b issue-10-work
  echo "x = 2" > "$BREPO3/backend/app.py"
  git -C "$BREPO3" add . && git -C "$BREPO3" commit -q -m "change"
  echo "# Issue 10" > "$T/issue10c.md"
  out=$(BLIND_READER_CMD="nonexistent-model-binary-xyz" python3 "$BLIND_READER" --repo "$BREPO3" --base main --spec docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md --issue-file "$T/issue10c.md" --worktree-out "$T/bws3" --out "$T/brep3.md" 2>&1); rc=$?
  if [ "$rc" -ne 0 ]; then
    ok "I49-AC11_blind_reader_fails_closed"
  else
    bad "I49-AC11_blind_reader_fails_closed" "expected rc!=0 when model CLI missing, got rc=$rc ($out)"
  fi
else
  bad "I49-AC11_blind_reader_fails_closed" "blind-first-reader.py missing"
fi

# I81-AC1..3: check-specs.py flags a spec adding a field to an existing model unless empty/default or named in earlier sealed tests
if [ -x "$SPEC_GATE" ]; then
  S11="$T/spec11"; setup_spec_repo "$S11"
  mkdir -p "$S11/backend/tests/acceptance"
  cat > "$S11/backend/tests/acceptance/test_i26_module_200.py" <<'EOF'
def test_i26_ac1_brand_row():
    Brand.objects.create(name="Acme", slug="acme")
EOF
  cat > "$S11/docs/specs/SPEC__ca-wp-to-django--module--220-test.md" <<'EOF'
# SPEC: Module -- 220 Test

Each imported row stores `extra_code`; one new migration adds that field to the four models.

## Acceptance Criteria

- **`I81-AC99`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S11" --spec docs/specs/SPEC__ca-wp-to-django--module--220-test.md 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && echo "$out" | grep -q "extra_code"; then
    ok "I81-AC1_spec_adds_field_without_default_flagged"
  else
    bad "I81-AC1_spec_adds_field_without_default_flagged" "expected rc!=0 naming extra_code, got rc=$rc ($out)"
  fi

  cat > "$S11/docs/specs/SPEC__ca-wp-to-django--module--220-test.md" <<'EOF'
# SPEC: Module -- 220 Test

Each imported row stores `extra_code`; one new migration adds that field to the four models.

## Acceptance Criteria

- **`I81-AC99`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S11" --spec docs/specs/SPEC__ca-wp-to-django--module--220-test.md 2>&1); rc_fail=$?
  cat > "$S11/docs/specs/SPEC__ca-wp-to-django--module--220-test.md" <<'EOF'
# SPEC: Module -- 220 Test

Each imported row stores `extra_code`; one new migration adds that field to the four models. The field is text, and it is empty on a row that did not come from the import.

## Acceptance Criteria

- **`I81-AC99`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out2=$(python3 "$SPEC_GATE" --root "$S11" --spec docs/specs/SPEC__ca-wp-to-django--module--220-test.md 2>&1); rc_pass=$?
  if [ "$rc_fail" -ne 0 ] && echo "$out" | grep -q "extra_code" && [ "$rc_pass" -eq 0 ]; then
    ok "I81-AC2_spec_adds_field_empty_passes"
  else
    bad "I81-AC2_spec_adds_field_empty_passes" "expected rc_fail!=0 (got $rc_fail) and rc_pass=0 (got $rc_pass): $out / $out2"
  fi

  cat > "$S11/docs/specs/SPEC__ca-wp-to-django--module--220-test.md" <<'EOF'
# SPEC: Module -- 220 Test

Each imported row stores `extra_code`; one new migration adds that field to the four models.

## Acceptance Criteria

- **`I81-AC99`**: Given x, When y, Then z. Planted fault: fails. Prior proof: none.
EOF
  out=$(python3 "$SPEC_GATE" --root "$S11" --spec docs/specs/SPEC__ca-wp-to-django--module--220-test.md 2>&1); rc_fail=$?
  cat > "$S11/backend/tests/acceptance/test_i26_module_200.py" <<'EOF'
def test_i26_ac1_brand_row():
    Brand.objects.create(name="Acme", slug="acme", extra_code="x")
EOF
  out2=$(python3 "$SPEC_GATE" --root "$S11" --spec docs/specs/SPEC__ca-wp-to-django--module--220-test.md 2>&1); rc_pass=$?
  if [ "$rc_fail" -ne 0 ] && echo "$out" | grep -q "extra_code" && [ "$rc_pass" -eq 0 ]; then
    ok "I81-AC3_spec_adds_field_named_in_sealed_tests_passes"
  else
    bad "I81-AC3_spec_adds_field_named_in_sealed_tests_passes" "expected rc_fail!=0 (got $rc_fail) and rc_pass=0 (got $rc_pass): $out / $out2"
  fi
fi

# I58-AC1 to I58-AC6: SCSS and TypeScript doc-comment gate (issue #58)
if [ -x "$DOC_GATE" ]; then
  # I58-AC1: SCSS partial missing opening doc comment
  F1="$T/scss1"; setup_doc_repo "$F1"; mkdir -p "$F1/frontend/scss/components"
  cat > "$F1/frontend/scss/components/_card.scss" <<'EOF'
.card { color: red; }
EOF
  out=$(python3 "$DOC_GATE" --root "$F1" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "frontend/scss/components/_card.scss:1:"; then
    ok "I58-AC1_scss_missing_doc_comment"
  else
    bad "I58-AC1_scss_missing_doc_comment" "expected rc!=0 naming frontend/scss/components/_card.scss:1:, got rc=$rc ($out)"
  fi

  # I58-AC2: SCSS See: anchor must exist in repository; valid block comment passes
  F2="$T/scss2"; setup_doc_repo "$F2"; mkdir -p "$F2/frontend/scss/abstracts"
  cat > "$F2/frontend/scss/abstracts/_tokens.scss" <<'EOF'
/// Tokens.
/// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#no-such-anchor
$bg: #fff;
EOF
  out_bad=$(python3 "$DOC_GATE" --root "$F2" 2>&1); rc_bad=$?
  F2_OK="$T/scss2_ok"; setup_doc_repo "$F2_OK"; mkdir -p "$F2_OK/frontend/scss/abstracts"
  cat > "$F2_OK/frontend/scss/abstracts/_tokens.scss" <<'EOF'
/* Tokens.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
 */
$bg: #fff;
EOF
  out_ok=$(python3 "$DOC_GATE" --root "$F2_OK" 2>&1); rc_ok=$?
  if [ "$rc_bad" -ne 0 ] && printf '%s' "$out_bad" | grep -qF "frontend/scss/abstracts/_tokens.scss:1:" && [ "$rc_ok" -eq 0 ] && printf '%s' "$out_ok" | grep -qF "docstrings ok: 1 files checked"; then
    ok "I58-AC2_scss_bad_see_anchor_and_valid_pass"
  else
    bad "I58-AC2_scss_bad_see_anchor_and_valid_pass" "expected rc_bad!=0 and rc_ok=0 with 1 file checked, got rc_bad=$rc_bad ($out_bad) rc_ok=$rc_ok ($out_ok)"
  fi

  # I58-AC3: TypeScript file missing opening doc comment
  F3="$T/ts3"; setup_doc_repo "$F3"; mkdir -p "$F3/frontend/src/types"
  cat > "$F3/frontend/src/types/brand-types.ts" <<'EOF'
export interface Brand { name: string; }
EOF
  out=$(python3 "$DOC_GATE" --root "$F3" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "frontend/src/types/brand-types.ts:1:"; then
    ok "I58-AC3_ts_missing_file_doc"
  else
    bad "I58-AC3_ts_missing_file_doc" "expected rc!=0 naming frontend/src/types/brand-types.ts:1:, got rc=$rc ($out)"
  fi

  # I58-AC4: TypeScript exported function missing JSDoc (line comment is not JSDoc)
  F4="$T/ts4"; setup_doc_repo "$F4"; mkdir -p "$F4/frontend/src/utils"
  cat > "$F4/frontend/src/utils/list-params.ts" <<'EOF'
/** File doc.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
 */

// line comment is not jsdoc
export function readParams() { return {}; }
EOF
  out=$(python3 "$DOC_GATE" --root "$F4" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "frontend/src/utils/list-params.ts:" && printf '%s' "$out" | grep -qF "readParams"; then
    ok "I58-AC4_ts_export_function_missing_jsdoc"
  else
    bad "I58-AC4_ts_export_function_missing_jsdoc" "expected rc!=0 naming readParams, got rc=$rc ($out)"
  fi

  # I58-AC5: TSX exported component without See: and exported class with external See:
  F5="$T/ts5"; setup_doc_repo "$F5"; mkdir -p "$F5/frontend/src/components"
  cat > "$F5/frontend/src/components/brand-card.tsx" <<'EOF'
/** File doc.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
 */

/** Component doc without See. */
export const BrandCard = () => <div />;

/** Class doc.
 * See: https://example.com/docs#real-section
 */
export class BrandStore {}
EOF
  out=$(python3 "$DOC_GATE" --root "$F5" 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -qF "BrandCard" && printf '%s' "$out" | grep -qF "BrandStore"; then
    ok "I58-AC5_tsx_export_component_and_class_bad_see"
  else
    bad "I58-AC5_tsx_export_component_and_class_bad_see" "expected rc!=0 naming BrandCard and BrandStore, got rc=$rc ($out)"
  fi

  # I58-AC6: valid SCSS, TS, and TSX pass (including plain exported constant and re-exported local hook)
  F6="$T/ts6"; setup_doc_repo "$F6"; mkdir -p "$F6/frontend/scss" "$F6/frontend/src/components" "$F6/frontend/src/hooks"
  cat > "$F6/frontend/scss/main.scss" <<'EOF'
/// Entry stylesheet.
/// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
@use "abstracts";
EOF
  cat > "$F6/frontend/src/components/brand-list.tsx" <<'EOF'
/** Brand list component module.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
 */

export const PAGE_SIZE = 10;

/** BrandList renders the brand list.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
 */
export default function BrandList() { return <div />; }
EOF
  cat > "$F6/frontend/src/hooks/use-brand-list.ts" <<'EOF'
/** Brand list hook module.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
 */

/** useBrandList loads brands from the API.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/SPEC.md#real-section
 */
const useBrandList = () => null;

export { useBrandList };
EOF
  out=$(python3 "$DOC_GATE" --root "$F6" 2>&1); rc=$?
  if [ "$rc" -eq 0 ] && printf '%s' "$out" | grep -qF "docstrings ok: 3 files checked"; then
    ok "I58-AC6_valid_scss_ts_tsx_pass_with_plain_const_and_reexport"
  else
    bad "I58-AC6_valid_scss_ts_tsx_pass_with_plain_const_and_reexport" "expected rc=0 with 3 files checked, got rc=$rc ($out)"
  fi
fi

print "trust-gates tests: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
