"""ARCH-2/3/4, COURSE-2/3/4/5/6, APP-5. Exercise the public exporter."""

import subprocess
import tempfile
import unittest
from pathlib import Path


def export(number, path, *args, check=True):
    return subprocess.run(
        ["sh", "scripts/prepare.sh", str(number), str(path), *args],
        capture_output=True,
        text=True,
        check=check,
        timeout=20,
    )


class Workspace(unittest.TestCase):
    def test_invalid_does_not_clobber(self):
        self.assertTrue(Path("scripts/prepare.sh").is_file())
        with tempfile.TemporaryDirectory() as tmp:
            existing = Path(tmp) / "existing"
            existing.mkdir()
            sentinel = existing / "app.py"
            sentinel.write_text("learner work")
            self.assertTrue(export(1, existing, check=False).returncode)
            self.assertEqual(sentinel.read_text(), "learner work")
            for n, args in [
                (0, ()),
                (4, ()),
                ("lab1", ()),
                (2, ("--old",)),
                (3, ("--solution", "extra")),
            ]:
                dest = Path(tmp) / "bad"
                self.assertTrue(export(n, dest, *args, check=False).returncode)
                self.assertFalse(dest.exists())

    def test_starter_solution_and_shared_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n in (1, 2, 3):
                starter = Path(tmp) / f"lab {n}"
                solution = Path(tmp) / f"answer {n}"
                export(n, starter)
                export(n, solution, "--solution")
                for directory in (starter, solution):
                    for name in ("GUIDE.md", "worksheet.md", "tests/smoke-test.sh"):
                        self.assertTrue((directory / name).is_file(), name)
                    for path in directory.rglob("*"):
                        self.assertFalse(path.is_symlink())
                        self.assertNotIn(path.name, (".env", "secrets", "__pycache__", ".DS_Store"))
                self.assertFalse((starter / "README.md").exists())
                self.assertTrue((solution / "README.md").is_file())
                self.assertFalse((starter / "Dockerfile").exists())
                self.assertFalse((starter / "api/Dockerfile").exists() and n == 3)
                self.assertEqual((starter / "compose.yaml").exists(), n == 2)
                if n == 2:
                    self.assertIn("TODO", (starter / "compose.yaml").read_text())
                    self.assertTrue((starter / "api/Dockerfile").exists())
                if n == 3:
                    self.assertTrue((starter / "frontend/index.html").exists())
                    for name in ("api/app.py", "api/requirements.txt", "postgres/init.sql"):
                        self.assertEqual(
                            (starter / name).read_bytes(),
                            (Path(tmp) / "lab 2" / name.replace("postgres/", "db/")).read_bytes(),
                        )
                    for file in (
                        "compose.yaml",
                        "compose.dev.yaml",
                        "compose.deploy.yaml",
                        "scripts/restore.sh",
                        "scripts/backup.sh",
                        "nginx/nginx.conf",
                    ):
                        self.assertTrue((solution / file).is_file(), file)
                for bad in (
                    "https://example.invalid",
                    "http://127.0.0.1:bad",
                    "http://127.0.0.1:80@example.com",
                    "http://127.0.0.1:65536",
                ):
                    result = subprocess.run(
                        ["sh", "tests/smoke-test.sh", bad],
                        cwd=starter,
                        capture_output=True,
                        timeout=5,
                    )
                    self.assertEqual(result.returncode, 2)
