"""CHECK-1..4. Real Git fixtures for policy entry points, no local hooks required."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Policy(unittest.TestCase):
    def setUp(self):
        self.tool = Path("scripts/policy.py").resolve()
        self.assertTrue(self.tool.exists())
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")

    def call(self, *args):
        return subprocess.run(
            args,
            cwd=self.repo,
            text=True,
            capture_output=True,
            env={"PATH": os.environ["PATH"], "HOME": str(self.repo), "GIT_CONFIG_NOSYSTEM": "1"},
            timeout=15,
        )

    def git(self, *args):
        result = self.call("git", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def policy(self, *args, ok):
        result = self.call(sys.executable, str(self.tool), *args)
        self.assertEqual(result.returncode == 0, ok, result.stderr or result.stdout)
        if not ok:
            self.assertTrue(result.stderr)
        return result.stderr

    def put(self, name, text="fixture"):
        path = self.repo / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text)
        self.git("add", "--", name)

    def test_commit_message(self):
        for message in (
            "docs: Explain the lifecycle",
            "feat(web): Show progress",
            "ci: Run browser checks",
        ):
            self.put("message", message + "\n\nBody")
            self.policy("message", "message", ok=True)
        for message in (
            "chore: ",
            "update code",
            "fix: 修復",
            "invalid: Fix it",
            "feat: fix issues",
        ):
            self.put("message", message)
            self.policy("message", "message", ok=False)

    def test_staged_paths_and_content(self):
        self.put("labs/app/.env.example", "DB_PASSWORD=\n")
        self.put("docs/specs/website.md")
        self.policy("staged", ok=True)
        for name in (
            "labs/app/.env",
            "secrets/db_password",
            "dist/index.html",
            "work/x",
            "labs/app/key.pem",
            "data.dump",
            "docs/specs/Bad-name.md",
            "docs/specs/sub/test.md",
            "docs/decisions/update.md",
        ):
            with self.subTest(path=name):
                self.put(name)
                self.assertIn(name, self.policy("staged", ok=False))
                self.git("rm", "-q", "--cached", "--", name)
        self.put("labs/app/.env.example", "DB_PASSWORD=leaked-test-value\n")
        (self.repo / "labs/app/.env.example").write_text("DB_PASSWORD=\n")
        error = self.policy("staged", ok=False)
        self.assertNotIn("leaked-test-value", error)

    def test_range(self):
        self.put("docs/decisions/one_decision.md")
        self.git("commit", "-qm", "docs: Record evidence")
        self.policy("range", "0" * 40, "HEAD", ok=True)
        base = self.git("rev-parse", "HEAD")
        self.put("app.py")
        self.git("commit", "-qm", "feat: Add an application")
        self.policy("range", base, "HEAD", ok=False)
        self.put("docs/decisions/one_decision.md", "updated")
        self.git("commit", "-qm", "docs: Describe the application")
        self.policy("range", base, "HEAD", ok=True)
        self.put("docs/decisions/new_decision.md")
        self.git("commit", "-qm", "wrong format")
        self.policy("range", base, "HEAD", ok=False)

    def test_agent_guide_and_commands(self):
        guide = Path("AGENTS.md").read_text()
        self.assertLess(len(guide.encode()), 5000)
        for name in ("check", "browser", "integration", "hooks"):
            self.assertIn("make " + name, guide)
            subprocess.run(["make", "-n", name], check=True, capture_output=True)
        for hook in ("pre-commit", "commit-msg"):
            self.assertTrue(os.access(".githooks/" + hook, os.X_OK))
        workflow = Path(".github/workflows/course.yml").read_text()
        for name in (
            "push",
            "pull_request",
            "make check",
            "make browser",
            "make integration",
            "policy.py range",
        ):
            self.assertIn(name, workflow)

    def test_range_catches_removed_local_data(self):
        self.put("docs/decisions/one_decision.md")
        self.git("commit", "-qm", "docs: Begin the change")
        for i, name in enumerate((".env", "labs/.env.example", "copy.dump")):
            with self.subTest(name=name):
                base = self.git("rev-parse", "HEAD")
                self.put(name, "DB_PASSWORD=hidden-fixture\n")
                self.git("commit", "-qm", "feat: Add fixture")
                self.git("rm", "-q", name)
                self.put("docs/decisions/one_decision.md", str(i))
                self.git("commit", "-qm", "docs: Record removal")
                error = self.policy("range", base, "HEAD", ok=False)
                self.assertIn(name, error)
                self.assertNotIn("hidden-fixture", error)

    def test_pages_deploy_gate(self):
        """CHECK-5. Main pushes publish validated output, PRs cannot deploy."""
        workflow = Path(".github/workflows/course.yml").read_text()
        self.assertIn("  push:\n    branches: [main]", workflow)
        self.assertIn("  pull_request:", workflow)
        checks, deploy = workflow.split("\n  deploy:\n")
        condition = "if: github.event_name == 'push' && github.ref == 'refs/heads/main'"
        self.assertIn(condition, checks)
        self.assertLess(
            checks.index("make integration"), checks.index("actions/upload-pages-artifact@")
        )
        self.assertIn("path: dist", checks)
        self.assertNotIn(": write", checks)
        for item in (
            condition,
            "needs: course",
            "pages: write",
            "id-token: write",
            "name: github-pages",
            "actions/deploy-pages@",
            "outputs.page_url",
        ):
            self.assertIn(item, deploy)
        self.assertNotIn("actions/checkout", deploy)
