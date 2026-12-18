"""Acceptance tests for module 320, a WordPress login with a space (issue #180, batch B11, hole 10).

WordPress lets a login hold spaces, as in `mike t`, and the account's username
rule did not, so such a user was rejected and had no account after the
migration. The lead decided to accept them: the auth service has its own
username rule. A login the rule still refuses is named, never cleaned.

The helpers are module 320's own, read from its sealed test file, which is
not changed: a scratch copy of the WordPress users, the import, and the login.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

from test_i33_module_320 import (
    accounts,
    explain,
    flush,
    lines_of,
    login,
    manage,
    run_import,
    scratch,
    set_password,
    summary,
)


def rename(user_id, login_sql):
    """Return the statement that gives a user of the scratch source another login, written as an SQL expression.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return f"UPDATE wp_users SET user_login = {login_sql} WHERE ID = {user_id};"


def test_i180_hole10_a_login_with_a_space_gets_an_account_that_logs_in():
    """Users named `mike t` and `Ana de la Cruz` are imported under those exact names, and one then logs in.

    Planted fault: the username rule is Django's own, which allows no space.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    with scratch(rename(3, "'mike t'"), rename(4, "'Ana de la Cruz'")) as database:
        flush()
        code, output = run_import(database=database)
        last, _ = summary(output)
        assert (code, last) == (0, "accounts: created 9, existing 0, rejected 0, missing 0"), output[-800:]
        names = {fields["wp_user_id"]: name for name, fields in accounts().items()}
        assert (names.get(3), names.get(4)) == ("mike t", "Ana de la Cruz"), names
        status, body = login("mike t", set_password("mike t"))
        assert status == 200, (status, body)


def test_i180_hole10_a_login_the_rule_refuses_is_named_and_not_cleaned():
    """A space at either end, a space that is not the plain one, and another symbol are each rejected by name.

    None of the four gets an account under a tidied name. The login box trims
    the ends of what is typed, so a name that ends in a space could never log in.

    Planted fault: the login is trimmed, or its no-break space made a plain one, and the account is created.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    changes = (
        rename(2, "' sarah k'"),
        rename(3, "'mike t '"),
        rename(4, "CONCAT('ana', CONVERT(0xC2A0 USING utf8mb4), 'b')"),
        rename(5, "'bad name!'"),
    )
    with scratch(*changes) as database:
        flush()
        code, output = run_import(database=database)
        _, counts = summary(output)
        assert (code, counts.get("created"), counts.get("rejected")) == (1, 5, 4), output[-800:]
        for user_id in (2, 3, 4, 5):
            start = f"rejected account wp_user_id={user_id}: username"
            assert any(line.startswith(start) for line in lines_of(output)), (user_id, output[-800:])
        imported_ids = {fields["wp_user_id"] for fields in accounts().values()}
        assert imported_ids == {1, 6, 7, 8, 9}, imported_ids


def test_i180_hole10_the_migrations_match_the_username_rule():
    """`makemigrations --check` finds nothing to make: the rule and its migration were committed together.

    Planted fault: the username rule is changed and its migration is left out.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    done = manage("makemigrations", "--check", "--dry-run")
    assert done.returncode == 0, explain(done)
