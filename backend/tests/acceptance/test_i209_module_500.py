"""Acceptance tests for module 500, which of the README's blocks runs the README's own test (issue #209).

The README's own test leaves out the one block that runs it, or it would run
inside itself. It took every block that names its file for that block, so
when the gate block began to name the file, it was left out too, and its
lines were then "not printed".

Each test checks one criterion, I209-AC1 and I209-AC2. They read text and need
no stack, so a change to the README that confuses the README's own test fails
here, with the other tests, and not only in its own long run.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
"""

from test_i28_module_500 import CHECKS_HEADING, OWN_TEST, runs_own_test, the_section

OWN_PATH = f"backend/tests/acceptance/{OWN_TEST}"


def test_i209_ac1_one_block_runs_this_pages_own_test_and_the_gates_are_not_it():
    """I209-AC1: of all the README's blocks, only the last one under Run The Checks runs the README's own test.

    The gate block names the file and is not that block, so it is run and its
    lines are compared with what the README states.

    Planted fault: a block counts when it names the file.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#acceptance-criteria
    """
    page = the_section()
    checks = page.under(CHECKS_HEADING)
    own = [block.line for block in page.blocks if runs_own_test(block.body)]
    assert own == [checks[-1].line], f"blocks that count as running {OWN_TEST}: README lines {own}"
    gates = [block for block in checks if "gate 500 " in block.body]
    assert len(gates) == 1 and OWN_TEST in gates[0].body, "Given failed: no gate block names the file"
    assert gates[0].stated, "Given failed: the gate block states no output"


def test_i209_ac2_pytest_on_the_file_or_its_folder_counts_and_the_name_alone_does_not():
    """I209-AC2: a block counts when `pytest` runs the file or its whole folder, however the line is written.

    Planted fault: only the file is looked for, so a block that runs the whole folder is missed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#acceptance-criteria
    """
    runs_it = [
        f"backend/.venv/bin/pytest {OWN_PATH}\n",
        f"python3 -m pytest -q \\\n  {OWN_PATH}::test_i28_ac2_the_eleven_headings_in_order\n",
        f"(cd backend && .venv/bin/pytest tests/acceptance/{OWN_TEST})\n",
        "backend/.venv/bin/pytest backend/tests/acceptance\n",
        "(cd backend && .venv/bin/pytest tests/acceptance/)\n",
    ]
    names_it = [
        f"gate 500 a331a7e {OWN_PATH} \\\n  --allow-seal-break 'a reason'\n",
        f"python3 scripts/trust-gates/check-evidence.py --repo . --test-dir {OWN_PATH}\n",
        f"git diff a331a7e -- {OWN_PATH}\nbackend/.venv/bin/pytest backend/tests/acceptance/test_i19_module_100.py\n",
        f"backend/.venv/bin/pytest backend/tests/acceptance --ignore={OWN_PATH}\n",
        "authservice/.venv/bin/pytest authservice/tests/acceptance\n",
    ]
    assert [body for body in runs_it if not runs_own_test(body)] == [], "these run the test and were not counted"
    assert [body for body in names_it if runs_own_test(body)] == [], "these do not run the test and were counted"
