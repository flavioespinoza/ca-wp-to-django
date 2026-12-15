"""Management command compiling the SCSS tree with Dart Sass: `manage.py compile_scss` (decision 400.2).

The compiler comes from the Python package `sass-embedded`, which is installed for
the build step only (backend/requirements-scss.txt) and is not in the running image.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#decisions
"""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

# The theme layer alone, which the swap test reads, and the whole stylesheet, which the site serves.
ENTRIES = ("theme.scss", "main.scss")


class Command(BaseCommand):
    """Compile SCSS files to CSS, and fail when any of them has an error.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command
    """

    help = "Compile the SCSS source tree to CSS with Dart Sass. Needs Python only."
    # The build has no database and serves no page, so there is nothing for the checks to read.
    requires_system_checks = []

    def add_arguments(self, parser):
        """Declare the files to compile and the two folders.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command
        """
        parser.add_argument(
            "entries",
            nargs="*",
            default=ENTRIES,
            help="Files to compile, relative to the source folder (default: theme.scss main.scss).",
        )
        parser.add_argument("--source-dir", type=Path, default=settings.FRONTEND_DIR / "scss")
        parser.add_argument("--output-dir", type=Path, default=settings.FRONTEND_DIR / "dist")

    def handle(self, *args, **options):
        """Compile every entry first, then put the results in place, so a failure writes no file.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command
        """
        try:
            from sass_embedded.simple import CLI, CompileOptions
        except ImportError as exc:
            raise CommandError("sass-embedded is not installed: see backend/requirements-scss.txt") from exc

        # The package's own compile_file drops what Sass says when a file compiles, so its command is run here
        # and a warning is printed.
        sass = CLI(CompileOptions())
        source_dir, output_dir = options["source_dir"], options["output_dir"]
        compiled = [(entry, Path(entry).with_suffix(".css")) for entry in options["entries"]]
        with TemporaryDirectory() as scratch:
            for entry, css in compiled:
                source, target = source_dir / entry, Path(scratch) / css
                if not source.is_file():
                    raise CommandError(f"SCSS file not found: {source}")
                target.parent.mkdir(parents=True, exist_ok=True)
                # A failed compile leaves a file that only shows the error, so nothing is copied after one.
                done = subprocess.run(sass.command_with_path(source, target), capture_output=True, text=True)
                if done.returncode != 0:
                    raise CommandError(f"{source} did not compile.\n{done.stdout}{done.stderr}")
                if done.stderr:
                    self.stderr.write(f"{source}:\n{done.stderr}")
            for entry, css in compiled:
                (output_dir / css).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(Path(scratch) / css, output_dir / css)
                self.stdout.write(f"{source_dir / entry} -> {output_dir / css}")
