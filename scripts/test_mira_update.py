#!/usr/bin/env python3
"""Integration regression tests for the update CLI, using only temporary Git repos."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name("mira_update.sh")


def run(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_AUTHOR_NAME="Mira Test",
        GIT_AUTHOR_EMAIL="mira-test@example.invalid",
        GIT_COMMITTER_NAME="Mira Test",
        GIT_COMMITTER_EMAIL="mira-test@example.invalid",
        GIT_TERMINAL_PROMPT="0",
    )
    return subprocess.run(args, cwd=cwd, env=env, text=True,
                          capture_output=True, check=check, timeout=30)


class UpdateContract(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.remote = self.root / "remote.git"
        self.writer = self.root / "writer"
        self.checkout = self.root / "checkout"
        run(self.root, "git", "init", "-q", "--bare", "--initial-branch=main", str(self.remote))
        run(self.root, "git", "clone", "-q", str(self.remote), str(self.writer))
        (self.writer / "content").write_text("base\n")
        run(self.writer, "git", "add", "content")
        run(self.writer, "git", "commit", "-qm", "base")
        run(self.writer, "git", "push", "-qu", "origin", "main")
        run(self.root, "git", "clone", "-q", str(self.remote), str(self.checkout))
        self.base = self.head()
        (self.writer / "content").write_text("next\n")
        run(self.writer, "git", "commit", "-qam", "next")
        run(self.writer, "git", "push", "-q")
        self.target = run(self.writer, "git", "rev-parse", "HEAD").stdout.strip()

    def head(self) -> str:
        return run(self.checkout, "git", "rev-parse", "HEAD").stdout.strip()

    def cache_remote(self) -> None:
        run(self.checkout, "git", "fetch", "-q", "origin")

    def go_offline(self) -> None:
        run(self.checkout, "git", "remote", "set-url", "origin", str(self.root / "missing.git"))

    def update(self, *args: str, status: str, code: int = 0) -> str:
        result = run(self.checkout, "sh", str(SCRIPT), *args, check=False)
        detail = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, detail)
        self.assertIn("status=" + status + "\n", result.stdout, detail)
        return detail

    def test_no_fetch_is_truly_offline(self) -> None:
        self.cache_remote()
        self.go_offline()
        self.update("--no-fetch", "--skip-validate", status="updated")
        self.assertEqual(self.head(), self.target)

    def test_normal_update_fetches_and_advances(self) -> None:
        self.update("--skip-validate", status="updated")
        self.assertEqual(self.head(), self.target)

    def test_dry_run_no_mutation(self) -> None:
        self.cache_remote()
        self.go_offline()
        self.update("--no-fetch", "--dry-run", status="would_update")
        self.assertEqual(self.head(), self.base)
        self.assertEqual(run(self.checkout, "git", "status", "--porcelain").stdout, "")

    def test_dirty_blocks(self) -> None:
        self.cache_remote()
        (self.checkout / "content").write_text("local\n")
        self.update("--no-fetch", status="blocked_dirty_worktree", code=1)
        self.assertEqual(self.head(), self.base)
        self.assertEqual((self.checkout / "content").read_text(), "local\n")

    def test_current(self) -> None:
        self.go_offline()
        self.update("--no-fetch", status="already_current")
        self.assertEqual(self.head(), self.base)

    def test_ahead_blocks(self) -> None:
        (self.checkout / "content").write_text("ahead\n")
        run(self.checkout, "git", "commit", "-qam", "local")
        before = self.head()
        self.update("--no-fetch", status="blocked_ahead", code=1)
        self.assertEqual(self.head(), before)

    def test_diverged_blocks(self) -> None:
        self.cache_remote()
        (self.checkout / "content").write_text("diverged\n")
        run(self.checkout, "git", "commit", "-qam", "local")
        before = self.head()
        self.update("--no-fetch", status="blocked_diverged", code=1)
        self.assertEqual(self.head(), before)

    def test_detached_offline_update(self) -> None:
        self.cache_remote()
        run(self.checkout, "git", "switch", "-q", "--detach")
        self.go_offline()
        self.update("--no-fetch", "--skip-validate", status="updated")
        self.assertEqual(self.head(), self.target)

    def test_validation_failure_explicit_after_advance(self) -> None:
        scripts = self.writer / "scripts"
        scripts.mkdir()
        (scripts / "validate_repo.py").write_text("raise SystemExit(7)\n")
        run(self.writer, "git", "add", "scripts")
        run(self.writer, "git", "commit", "-qm", "failing validation")
        run(self.writer, "git", "push", "-q")
        expected = run(self.writer, "git", "rev-parse", "HEAD").stdout.strip()
        self.update(status="validation_failed", code=1)
        self.assertEqual(self.head(), expected)

    def test_fetch_failure_explicit(self) -> None:
        self.go_offline()
        self.update(status="fetch_failed", code=1)
        self.assertEqual(self.head(), self.base)


if __name__ == "__main__":
    unittest.main(verbosity=2)
