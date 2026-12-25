"""WEB-1..5, ARCH-2 and CHECK-1. Validate published content, including ZIP input."""

import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.test_workspace import export


class StaticSite(unittest.TestCase):
    def test_safe_markdown_and_invalid_reference(self):
        from website.build import render, validate

        self.assertNotIn("<script>", render("<script>alert(1)</script>"))
        self.assertIn("<table", render("a | b\n---|---\n1|2"))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            page = root / "index.html"
            page.write_text('<h1 id="a">A</h1><a href="#a">ok</a>')
            validate(root)
            for target in ("missing.html", "index.html#missing", "../outside", "/bad"):
                page.write_text(f'<a href="{target}">broken</a>')
                with self.assertRaises(ValueError):
                    validate(root)

    def test_public_build_and_exact_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dist"
            subprocess.run([sys.executable, "-m", "website.build", "--out", str(dest)], check=True)
            self.assertEqual(
                {p.name for p in dest.rglob("*.html")},
                {
                    "index.html",
                    "resources.html",
                    "syllabus.html",
                    "prerequisites.html",
                    "transfer.html",
                    *(f"lab{n}{suffix}.html" for n in (1, 2, 3) for suffix in ("", "-worksheet")),
                },
            )
            self.assertEqual(
                {p.name for p in (dest / "downloads").iterdir()},
                {f"lab{n}{suffix}" for n in (1, 2, 3) for suffix in (".zip", "-worksheet.md")},
            )
            self.assertEqual(len(list(dest.rglob("*.zip"))), 3)
            for n in (1, 2, 3):
                guide = (dest / f"lab{n}.html").read_text()
                self.assertIn("學習目標", guide)
                self.assertIn("tests/smoke-test.sh", guide)
                self.assertIn('id="task-6"', guide)
                self.assertNotIn("-solution.zip", guide)
                stem = f"lab{n}"
                root = Path(tmp) / stem
                export(n, root)
                expected = {
                    f"{stem}/" + str(p.relative_to(root)): p.read_bytes()
                    for p in root.rglob("*")
                    if p.is_file()
                }
                with zipfile.ZipFile(dest / "downloads" / (stem + ".zip")) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual({name: z.read(name) for name in z.namelist()}, expected)
            self.assertFalse(list(dest.rglob(".env")))
            self.assertFalse(list(dest.rglob("*.py")))

    def test_missing_headings_fail_at_build_time(self):
        from unittest.mock import patch

        from website import build

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for lab in sorted(Path("labs").glob("lab*")):
                path = root / "labs" / lab.name
                path.mkdir(parents=True)
                (path / "worksheet.md").write_text("sheet")
                source = (lab / "README.md").read_text()
                (path / "README.md").write_text(source)
            with patch.object(build, "ROOT", root):
                self.assertEqual(len(build.read_labs()), 3)
                for heading in ("### Milestone 3", "## 背景"):
                    with self.subTest(heading=heading):
                        (path / "README.md").write_text(
                            source.replace(heading, heading.lstrip("# "))
                        )
                        with self.assertRaises(ValueError):
                            build.read_labs()

    def test_student_rebuild_and_readme(self):
        from website.build import build

        readme = Path("README.md").read_text()
        for name in ("teaching-guide", "common-mistakes", "grading-rubric"):
            self.assertIn(f"(instructor/{name}.md)", readme)
        for n in (1, 2, 3):
            self.assertIn(f"(solutions/lab0{n}/README.md)", readme)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dist"
            build(dest)
            old = [dest / "teaching-guide.html", dest / "downloads/lab1-solution.zip"]
            for path in old:
                path.write_text("previous output")
            build(dest)
            for path in old:
                self.assertFalse(path.exists())
            unknown = dest / "notes.txt"
            unknown.write_text("keep")
            with self.assertRaises(ValueError):
                build(dest)
            self.assertEqual(unknown.read_text(), "keep")
