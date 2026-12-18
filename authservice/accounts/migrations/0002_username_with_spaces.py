"""The account's username rule allows spaces between its characters; no column and no row changes (issue #180).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
"""

from django.db import migrations, models

import accounts.models


class Migration(migrations.Migration):
    """Give `Account.username` the service's own rule in place of Django's.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    dependencies = [("accounts", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="account",
            name="username",
            field=models.CharField(max_length=150, unique=True, validators=[accounts.models.UsernameValidator()]),
        ),
    ]
