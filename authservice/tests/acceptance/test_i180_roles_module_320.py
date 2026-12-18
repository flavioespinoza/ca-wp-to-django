"""Acceptance tests for module 320, the five WordPress roles and a login kept as written (issue #180, batch B11).

Only `administrator` and `subscriber` were mapped, so a WordPress editor,
author, or contributor had no account after the migration. The lead decided
that an editor is an `editor`, and an author and a contributor are `reader`.
Any other role, or none, is still rejected and named. The role was found by
searching the stored text, so a malformed value could make an `editor`; the
value is read strictly now, and a malformed one is rejected. And a login that the
account's own normalizing would change was stored changed; it is rejected and
named instead, because the import never changes what WordPress holds.

The helpers are module 320's own, read from its sealed test file.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

from test_i33_module_320 import accounts, claims, flush, lines_of, login, run_import, scratch, set_password, summary

NO_ROLE = "DELETE FROM wp_usermeta WHERE user_id = {} AND meta_key = 'wp_capabilities';"


def roles_value(user_id, value):
    """Return the statement that stores `value` as a user's WordPress roles in the scratch source.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return f"UPDATE wp_usermeta SET meta_value = '{value}' WHERE user_id = {user_id} AND meta_key = 'wp_capabilities';"


def one_role(user_id, role):
    """Return the statement that gives a user of the scratch source one WordPress role, in WordPress's stored form.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return roles_value(user_id, f'a:1:{{s:{len(role)}:"{role}";b:1;}}')


def stored_login(user_id, text):
    """Return the statement that gives a user of the scratch source another login, sent as its exact bytes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return f"UPDATE wp_users SET user_login = CONVERT(0x{text.encode().hex()} USING utf8mb4) WHERE ID = {user_id};"


def test_i180_every_role_wordpress_ships_gets_an_account():
    """With users 3, 4, and 5 an editor, an author, and a contributor, all nine are imported with the mapped role.

    The WordPress editor then logs in, and the access token says `editor`.

    Planted fault: the map knows only `administrator` and `subscriber`, so the three are rejected.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    with scratch(one_role(3, "editor"), one_role(4, "author"), one_role(5, "contributor")) as database:
        flush()
        code, output = run_import(database=database)
        last, _ = summary(output)
        assert (code, last) == (0, "accounts: created 9, existing 0, rejected 0, missing 0"), output[-800:]
        found = accounts()
        roles = {fields["wp_user_id"]: fields["role"] for fields in found.values()}
        assert roles == {1: "editor", 3: "editor", **dict.fromkeys((2, 4, 5, 6, 7, 8, 9), "reader")}, roles
        name = next(name for name, fields in found.items() if fields["wp_user_id"] == 3)
        status, body = login(name, set_password(name))
        assert (status, claims(body).get("role")) == (200, "editor"), (status, claims(body))


def refused_one_by_one(changes):
    """Import a scratch source with users 2 to 9 changed; assert that all eight are named and only `admin` is in.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    assert len(changes) == 8, len(changes)
    with scratch(*changes) as database:
        flush()
        code, output = run_import(database=database)
        _, counts = summary(output)
        made = {fields["wp_user_id"]: fields["role"] for fields in accounts().values()}
        assert made == {1: "editor"}, (made, output[-1200:])
        assert (code, counts.get("created"), counts.get("rejected")) == (1, 1, 8), output[-1200:]
        for user_id in range(2, 10):
            start = f"rejected account wp_user_id={user_id}:"
            assert any(line.startswith(start) for line in lines_of(output)), (user_id, output[-1200:])


def test_i180_any_other_role_or_none_is_still_rejected_and_named():
    """A plugin's role, a role in another case, no role in four forms, and two roles in two forms are each rejected.

    This holds before the new map too: it guards what the map must not change.

    Planted fault: a role is matched by part of its name, or an unknown one becomes `reader`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    refused_one_by_one(
        [
            one_role(2, "shop_editor"),
            one_role(3, "Editor"),
            NO_ROLE.format(4),
            roles_value(5, ""),
            roles_value(6, "a:0:{}"),
            roles_value(7, 'a:1:{s:13:"administrator";b:0;}'),
            roles_value(8, 'a:2:{s:10:"subscriber";b:1;s:13:"administrator";b:1;}'),
            roles_value(9, 'a:2:{s:10:"subscriber";b:1;s:11:"shop_editor";b:1;}'),
        ]
    )


def test_i180_a_malformed_roles_value_never_becomes_an_account():
    """Eight stored values that hold `"administrator";b:1;` and are not that one role are each rejected, none an editor.

    In order: the name inside another, well-formed string; the same with a
    wrong length; with no string around it; a length that is too long; a false
    role before it, and a true one, under a count of one; something after the
    end; and an array inside the array.

    Planted fault: the role is found by searching the stored text for its name.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    admin = 's:13:"administrator";b:1;'
    refused_one_by_one(
        [
            roles_value(2, 'a:1:{s:21:"x"administrator";b:1;";b:1;}'),
            roles_value(3, 'a:1:{s:30:"x"administrator";b:1;";b:0;}'),
            roles_value(4, 'a:1:{GARBAGE"administrator";b:1;}'),
            roles_value(5, 'a:1:{s:99:"administrator";b:1;}'),
            roles_value(6, f'a:1:{{s:10:"subscriber";b:0;{admin}}}'),
            roles_value(7, f'a:1:{{s:10:"subscriber";b:1;{admin}}}'),
            roles_value(8, f"a:1:{{{admin}}}x"),
            roles_value(9, f'a:1:{{s:1:"x";a:1:{{{admin}}}}}'),
        ]
    )


def test_i180_a_role_set_to_false_does_not_count():
    """With `administrator` false beside a true `subscriber`, the user is a `reader`; a true `editor` is an `editor`.

    Planted fault: the array is refused for holding two entries, or the false role is taken.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    changes = (
        roles_value(3, 'a:2:{s:13:"administrator";b:0;s:10:"subscriber";b:1;}'),
        roles_value(4, 'a:2:{s:6:"author";b:0;s:6:"editor";b:1;}'),
    )
    with scratch(*changes) as database:
        flush()
        code, output = run_import(database=database)
        roles = {fields["wp_user_id"]: fields["role"] for fields in accounts().values()}
        assert (code, roles.get(3), roles.get(4)) == (0, "reader", "editor"), output[-800:]


def test_i180_a_login_that_would_be_stored_changed_is_rejected_and_named():
    """A full-width `mike` and a `jose` with a separate accent are rejected; an accent in one letter is kept as it is.

    Normalizing the first two would store another name than WordPress holds.

    Planted fault: the normalized login is stored, so the account's name is not the WordPress login.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    full_width, two_marks, one_letter = "\uff4d\uff49\uff4b\uff45", "jose\u0301", "ren\u00e9"
    changes = [stored_login(n, text) for n, text in ((3, full_width), (4, two_marks), (5, one_letter))]
    with scratch(*changes) as database:
        flush()
        code, output = run_import(database=database)
        _, counts = summary(output)
        assert (code, counts.get("created"), counts.get("rejected")) == (1, 7, 2), output[-800:]
        for user_id in (3, 4):
            start = f"rejected account wp_user_id={user_id}: username"
            assert any(line.startswith(start) for line in lines_of(output)), (user_id, output[-800:])
        names = {fields["wp_user_id"]: name for name, fields in accounts().items()}
        assert 3 not in names and 4 not in names and names.get(5) == one_letter, names
