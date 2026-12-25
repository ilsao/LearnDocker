"""Shared rules for the Git index, course checkout and CI commit range."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

TYPES = "feat|fix|perf|refactor|test|docs|style|build|ci|chore|revert"
SUBJECT = re.compile(rf"(?:{TYPES})(?:\([a-z0-9_-]+\))?: ([A-Za-z][ -~]+)")
SPEC = re.compile(r"docs/specs/[a-z][a-z0-9_]*\.md")
LOG = re.compile(r"docs/decisions/[a-zA-Z0-9_-]+_decision\.md")
LOCAL = {
    ".venv",
    "__pycache__",
    "node_modules",
    ".playwright-cli",
    ".ruff_cache",
    "dist",
    "output",
    "work",
    "backups",
    "secrets",
    ".uv-cache",
}
BLOCKED = {".pem", ".key", ".dump", ".zip", ".pyc", ".p12", ".log"}
COMPONENTS = ("architecture", "course", "application", "website", "checks")


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True)


def names(*args: str) -> list[str]:
    return [name for name in git(*args, "-z").split("\0") if name]


def subject(line: str) -> None:
    match = SUBJECT.fullmatch(line)
    if (
        not match
        or len(line) > 100
        or match[1].lower() in ("update code", "fix issues", "make improvements")
    ):
        raise ValueError("Expected a concise English subject: type(scope): Describe the change")


def check_path(name: str) -> None:
    path = Path(name)
    if (
        LOCAL.intersection(path.parts)
        or path.suffix.lower() in BLOCKED
        or path.name in {".DS_Store", ".practice-secret", "db_password", ".env"}
        or (path.name.startswith(".env.") and path.name != ".env.example")
    ):
        raise ValueError(f"{name}: local data or build output is not allowed")
    if name.startswith("docs/specs/") and not SPEC.fullmatch(name):
        raise ValueError(f"{name}: expected docs/specs/component_name.md")
    if name.startswith("docs/decisions/") and not LOG.fullmatch(name):
        raise ValueError(f"{name}: expected docs/decisions/task_decision.md")


def check_files(files: list[str], revision: str | None = None) -> None:
    for name in files:
        check_path(name)
        if Path(name).name == ".env.example":
            data = (
                git("show", revision + ":" + name)
                if revision is not None
                else Path(name).read_text()
            )
            for line in data.splitlines():
                key, _, value = line.partition("=")
                if (
                    not key.strip().startswith("#")
                    and re.search("pass(word)?|token|secret", key, re.I)
                    and value.strip()
                ):
                    raise ValueError(f"{name}: leave sensitive examples empty")


def checkout() -> None:
    files = names("ls-files", "--cached", "--others", "--exclude-standard")
    check_files(files)
    for component in COMPONENTS:
        spec = Path("docs/specs", component + ".md")
        if not spec.is_file() or not spec.read_text().strip():
            raise ValueError(f"{spec}: missing or empty specification")
    if not any(LOG.fullmatch(name) and Path(name).is_file() for name in files):
        raise ValueError("Missing task decision log")
    for name in files:
        if name.endswith(".sh") or name.startswith(".githooks/"):
            subprocess.run(["sh", "-n", "./" + name], check=True)
            subprocess.run(["shellcheck", "-s", "sh", "-S", "warning", "./" + name], check=True)


def history(before: str, after: str) -> None:
    end = git("rev-parse", "--verify", "--end-of-options", after + "^{commit}").strip()
    first = before == "0" * 40
    start = (
        git("hash-object", "-t", "tree", "/dev/null").strip()
        if first
        else git("rev-parse", "--verify", "--end-of-options", before + "^{commit}").strip()
    )
    commits = git("log", "--format=%H %P%x09%s", end if first else start + ".." + end)
    for entry in commits.splitlines():
        ancestry, _, line = entry.partition("\t")
        revision, *parents = ancestry.split()
        try:
            if len(parents) < 2:
                subject(line)
            # A later deletion does not remove a secret from earlier Git objects.
            changed = names(
                "diff-tree",
                "--root",
                "-r",
                "-m",
                "--no-commit-id",
                "--name-only",
                "--diff-filter=ACMR",
                revision,
            )
            check_files(changed, revision)
        except ValueError as error:
            raise ValueError(f"{revision}: {error}") from error
    files = names("diff", "--name-only", "--diff-filter=ACMR", start, end)
    if git("diff", "--name-only", start, end) and not any(LOG.fullmatch(f) for f in files):
        raise ValueError("Update docs/decisions/<task>_decision.md for the change set")
    subprocess.run(["git", "diff", "--check", start, end], check=True)


def main() -> None:
    """Exit nonzero with the offending path or revision, never the secret value."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("checkout")
    commands.add_parser("staged")
    commands.add_parser("message").add_argument("file", type=Path)
    span = commands.add_parser("range")
    span.add_argument("before")
    span.add_argument("after")
    args = parser.parse_args()
    if args.mode == "staged":
        check_files(names("diff", "--cached", "--name-only", "--diff-filter=ACMR"), revision="")
        subprocess.run(["git", "diff", "--cached", "--check"], check=True)
    elif args.mode == "message":
        subject(args.file.read_text().partition("\n")[0])
    elif args.mode == "range":
        history(args.before, args.after)
    else:
        checkout()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
