#!/usr/bin/env python3
"""Acceptance tests for the code docs first page, the stories page, and the short list of code pages (I153, I202).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#acceptance-criteria
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GEN_SCRIPT = REPO_ROOT / "scripts" / "docs" / "gen-py-stubs.py"
SCSS_SCRIPT = REPO_ROOT / "scripts" / "docs" / "extract-scss-docs.py"
COUNT_SCRIPT = REPO_ROOT / "scripts" / "docs" / "check-doc-counts.py"
SHOWN_PAGES = REPO_ROOT / "scripts" / "docs" / "shown-pages.json"
TYPEDOC_CONFIG = REPO_ROOT / "typedoc.docs.json"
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
    """Checks for Spec 510 I153-AC1 to I153-AC4 and I202-AC1 to I202-AC4."""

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
        """I153-AC3: Root pages sit beside python/, keeping theme: mkdocs."""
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
            self.assertTrue((out_dir / "python" / "index.md").is_file(), "Missing python/index.md")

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

    def test_i202_ac1_only_the_listed_files_have_a_page(self) -> None:
        """I202-AC1: Python, SCSS, and TypeScript each get a page per listed file and no other, and no test is listed."""
        shown = json.loads(SHOWN_PAGES.read_text(encoding="utf-8"))
        listed = [item["file"] for items in shown.values() for item in items]
        self.assertEqual(len(listed), len(set(listed)), "A file is listed twice")
        self.assertLessEqual(len(listed), 20, "The list is meant to stay short")
        self.assertFalse([f for f in listed if "/tests/" in f], "A test file is listed")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "docs-build"
            for script in (GEN_SCRIPT, SCSS_SCRIPT):
                proc = subprocess.run(
                    [sys.executable, str(script), "--root", str(REPO_ROOT), "--out", str(out_dir)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, f"{script.name} failed: {proc.stderr}")
            for lang in ("python", "scss"):
                pages = {
                    page.read_text(encoding="utf-8").splitlines()[0]
                    for page in (out_dir / lang).rglob("*.md")
                    if page != out_dir / lang / "index.md"
                }
                self.assertEqual(pages, {f"# `{item['file']}`" for item in shown[lang]}, lang)
                index = (out_dir / lang / "index.md").read_text(encoding="utf-8")
                for item in shown[lang]:
                    self.assertIn(item["file"], index)
                    self.assertIn(item["what"], index)

        entry_points = json.loads(TYPEDOC_CONFIG.read_text(encoding="utf-8"))["entryPoints"]
        self.assertEqual(sorted(entry_points), sorted(item["file"] for item in shown["typescript"]))

    def test_i202_ac2_a_listed_file_that_does_not_exist_stops_the_build(self) -> None:
        """I202-AC2: a page listed for a file that was renamed or deleted exits non-zero and names it."""
        for script, lang, gone in (
            (GEN_SCRIPT, "python", "backend/catalog/gone.py"),
            (SCSS_SCRIPT, "scss", "frontend/scss/_gone.scss"),
        ):
            with tempfile.TemporaryDirectory() as tmp:
                fake_repo = Path(tmp) / "repo"
                for rel in (FIRST_PAGE_SRC, STORIES_SRC, REPO_ROOT / "scripts/trust-gates/check-docstrings.py"):
                    target = fake_repo / rel.relative_to(REPO_ROOT)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(rel.read_bytes())
                shown = {"python": [], "typescript": [], "scss": []}
                shown[lang] = [{"file": gone, "what": "a file that is gone"}]
                (fake_repo / "scripts" / "docs").mkdir(parents=True)
                (fake_repo / "scripts" / "docs" / "shown-pages.json").write_text(json.dumps(shown), encoding="utf-8")
                proc = subprocess.run(
                    [sys.executable, str(script), "--root", str(fake_repo), "--out", str(Path(tmp) / "out")],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(proc.returncode, 0, f"{script.name} accepted a file that does not exist")
                self.assertIn(gone, proc.stderr)

    def test_i202_ac3_an_scss_file_without_a_comment_still_stops_the_build(self) -> None:
        """I202-AC3: the comment check covers every stylesheet, also one that has no page."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_repo = Path(tmp) / "repo"
            gate = fake_repo / "scripts" / "trust-gates" / "check-docstrings.py"
            gate.parent.mkdir(parents=True)
            gate.write_bytes((REPO_ROOT / "scripts" / "trust-gates" / "check-docstrings.py").read_bytes())
            (fake_repo / "scripts" / "docs").mkdir(parents=True)
            (fake_repo / "scripts" / "docs" / "shown-pages.json").write_text(
                json.dumps({"python": [], "typescript": [], "scss": []}), encoding="utf-8"
            )
            (fake_repo / "frontend" / "scss").mkdir(parents=True)
            (fake_repo / "frontend" / "scss" / "_bare.scss").write_text("$a: 1;\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCSS_SCRIPT), "--root", str(fake_repo), "--out", str(Path(tmp) / "out")],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("_bare.scss", proc.stderr)

    def test_i202_ac4_the_count_check_refuses_a_missing_page_and_an_unlisted_one(self) -> None:
        """I202-AC4: a listed stylesheet with no page fails, an unlisted page fails, and the files left out are counted."""
        shown = json.loads(SHOWN_PAGES.read_text(encoding="utf-8"))["scss"]
        slugs = [str(Path(item["file"]).relative_to("frontend/scss").with_suffix("")) for item in shown]
        for built, wanted in ((slugs, 0), (slugs[1:], 1), ([*slugs, "layout/_footer"], 1)):
            with tempfile.TemporaryDirectory() as tmp:
                for slug in ("", *built):
                    page = Path(tmp) / "scss" / slug / "index.html"
                    page.parent.mkdir(parents=True, exist_ok=True)
                    page.write_text("<html></html>", encoding="utf-8")
                proc = subprocess.run(
                    [sys.executable, str(COUNT_SCRIPT), "--root", str(REPO_ROOT), "--site", tmp, "--lang", "scss"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, wanted, proc.stdout + proc.stderr)
                self.assertIn("left out", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
