"""Read a WordPress user's stored roles: a PHP serialized array of role names to true or false (decision 320.14).

WordPress stores `a:1:{s:10:"subscriber";b:1;}`: one entry, a name of ten
bytes, true. Looking for a role's name in that text can find it inside another
string, so the value is read from its first byte to its last, by the counts
and lengths it states, and refused when anything does not fit.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

MOST_DIGITS = 6
FLAGS = {b'";b:0;': False, b'";b:1;': True}


class MalformedRoles(ValueError):
    """Raised for a stored value that is not a well-formed array of names to true or false.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """


def _number(data, start, mark):
    """Return the number written at `start` and the place after the `mark` that must follow it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    stop = data.find(mark, start)
    digits = data[start:stop]
    if stop < 0 or not digits.isdigit() or len(digits) > MOST_DIGITS or (len(digits) > 1 and digits.startswith(b"0")):
        raise MalformedRoles
    return int(digits), stop + len(mark)


def roles_set_true(value):
    """Return the names set to true, in their stored order; raise `MalformedRoles` when the value is not well formed.

    Lengths are counted in bytes, as PHP counts them. A name that is there twice is malformed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    data = value.encode()
    if not data.startswith(b"a:"):
        raise MalformedRoles
    count, at = _number(data, 2, b":{")
    found = {}
    for _ in range(count):
        if not data.startswith(b"s:", at):
            raise MalformedRoles
        length, at = _number(data, at + 2, b':"')
        name, flag = data[at : at + length], data[at + length : at + length + 6]
        if flag not in FLAGS or name in found:
            raise MalformedRoles
        found[name] = FLAGS[flag]
        at += length + 6
    if data[at:] != b"}":
        raise MalformedRoles
    return [name.decode("utf-8", "replace") for name, is_true in found.items() if is_true]
