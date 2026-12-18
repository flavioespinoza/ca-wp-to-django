#!/usr/bin/env python3
"""Acceptance tests for the code docs first page and stories page (I153-AC1 to I153-AC4).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#acceptance-criteria
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GEN_SCRIPT = REPO_ROOT / "scripts" / "docs" / "gen-py-stubs.py"
MKDOCS_CONFIG = REPO_ROOT / "mkdocs.docs.yml"
FIRST_PAGE_SRC = REPO_ROOT / "docs" / "DOC__ca-wp-to-django--docs-first-page.md"
STORIES_SRC = REPO_ROOT / "docs" / "DOC__ca-wp-to-django--why-we-did-it-this-way.md"

README_FIRST_LINKS = (
    "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/README.md#the-django-rebuild",
    "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling",
    "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--what-we-caught-in-the-old-site.md",
    "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md",
    "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--build-timeline.md",
)

CODE_AND_STORY_LINKS = (
    "python/index.md",
    "typescript/README.md",
    "scss/index.md",
    "why-we-did-it-this-way.md",
)

STORY_KEYWORDS = (
    "watermark",
    "redirect",
    "rating",
    "style",
    "difference",
)


def run_gen_stubs(root: Path, out_dir: Path) -> subprocess.CompletedProcess:
    """Run scripts/docs/gen-py-stubs.py against root and out_dir."""
    return subprocess.run(
        [sys.executable, str(GEN_SCRIPT), "--root", str(root), "--out", str(out_dir)],
        capture_output=True,
        text=True,
        check=False,
    )


class DocsFirstPageTests(unittest.TestCase):
    """Checks for Spec 510 I153-AC1 through I153-AC4."""

    def test_i153_ac1_first_page_copied_with_links_and_no_hardcoded_prose(self) -> None:
        """I153-AC1: index.md is copied byte-for-byte from docs/ with all links and no hardcoded prose."""
        self.assertTrue(FIRST_PAGE_SRC.is_file(), f"Missing {FIRST_PAGE_SRC}")
        gen_src = GEN_SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn(
            "# ca-wp-to-django Reference Documentation",
            gen_src,
            "gen-py-stubs.py must not hardcode landing-page heading",
        )
        self.assertNotIn(
            "Documentation generated from code comments in Python, TypeScript, and SCSS.",
            gen_src,
            "gen-py-stubs.py must not hardcode landing-page prose",
        )

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "docs-build"
            proc = run_gen_stubs(REPO_ROOT, out_dir)
            self.assertEqual(proc.returncode, 0, f"gen-py-stubs.py failed: {proc.stderr}")

            staged_index = out_dir / "index.md"
            self.assertTrue(staged_index.is_file(), "Missing staged index.md")
            self.assertEqual(
                staged_index.read_bytes(),
                FIRST_PAGE_SRC.read_bytes(),
                "Staged index.md must be byte-for-byte identical to source Markdown",
            )

            text = staged_index.read_text(encoding="utf-8")
            for url in README_FIRST_LINKS:
                self.assertIn(url, text, f"Missing README What To Read First link: {url}")
            for rel in CODE_AND_STORY_LINKS:
                self.assertIn(f"({rel})", text, f"Missing relative link: ({rel})")

    def test_i153_ac2_stories_page_copied_with_five_stories_and_links(self) -> None:
        """I153-AC2: why-we-did-it-this-way.md is copied byte-for-byte with 5 linked stories."""
        self.assertTrue(STORIES_SRC.is_file(), f"Missing {STORIES_SRC}")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "docs-build"
            proc = run_gen_stubs(REPO_ROOT, out_dir)
            self.assertEqual(proc.returncode, 0, f"gen-py-stubs.py failed: {proc.stderr}")

            staged_stories = out_dir / "why-we-did-it-this-way.md"
            self.assertTrue(staged_stories.is_file(), "Missing staged why-we-did-it-this-way.md")
            self.assertEqual(
                staged_stories.read_bytes(),
                STORIES_SRC.read_bytes(),
                "Staged why-we-did-it-this-way.md must be byte-for-byte identical to source Markdown",
            )

            text = staged_stories.read_text(encoding="utf-8")
            sections = re.split(r"(?m)^## ", text)[1:]
            self.assertEqual(len(sections), 5, f"Expected 5 story sections, found {len(sections)}")

            headings_lower = [sec.splitlines()[0].lower() for sec in sections]
            for kw in STORY_KEYWORDS:
                self.assertTrue(
                    any(kw in h for h in headings_lower),
                    f"No story heading matching keyword '{kw}': {headings_lower}",
                )

            link_re = re.compile(r"\[[^\]]+\]\(https://github\.com/flavioespinoza/ca-wp-to-django/[^)]+\)")
            for sec in sections:
                heading = sec.splitlines()[0]
                self.assertTrue(
                    link_re.search(sec),
                    f"Story section '{heading}' must link to its decision, issue, or spec",
                )

    def test_i153_ac3_menu_order_and_mkdocs_theme(self) -> None:
        """I153-AC3: Root pages sit beside python/01-app and python/02-tests, keeping theme: mkdocs."""
        mkdocs_text = MKDOCS_CONFIG.read_text(encoding="utf-8")
        self.assertRegex(
            mkdocs_text,
            r"(?m)^\s*name:\s*mkdocs\s*$",
            "mkdocs.docs.yml must keep theme name: mkdocs",
        )

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "docs-build"
            proc = run_gen_stubs(REPO_ROOT, out_dir)
            self.assertEqual(proc.returncode, 0, f"gen-py-stubs.py failed: {proc.stderr}")

            self.assertTrue((out_dir / "index.md").is_file(), "Missing root index.md")
            self.assertTrue(
                (out_dir / "why-we-did-it-this-way.md").is_file(),
                "Missing root why-we-did-it-this-way.md",
            )
            self.assertTrue((out_dir / "python" / "01-app").is_dir(), "Missing python/01-app")
            self.assertTrue((out_dir / "python" / "02-tests").is_dir(), "Missing python/02-tests")

    def test_i153_ac4_missing_source_markdown_exits_nonzero(self) -> None:
        """I153-AC4: gen-py-stubs.py exits non-zero if either source Markdown file is missing."""
        for present_name, missing_name in (
            (FIRST_PAGE_SRC.name, STORIES_SRC.name),
            (STORIES_SRC.name, FIRST_PAGE_SRC.name),
        ):
            with tempfile.TemporaryDirectory() as tmp:
                fake_repo = Path(tmp) / "repo"
                (fake_repo / "docs").mkdir(parents=True)
                (fake_repo / "docs" / present_name).write_text("# Present\n", encoding="utf-8")
                out_dir = Path(tmp) / "out"
                proc = run_gen_stubs(fake_repo, out_dir)
                self.assertNotEqual(
                    proc.returncode,
                    0,
                    f"gen-py-stubs.py must exit non-zero when {missing_name} is missing",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
