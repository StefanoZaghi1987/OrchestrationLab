import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_isolated  # noqa: E402

LOGIN = {"CLAUDE_CODE_OAUTH_TOKEN": "secret-value"}


class RunIsolatedTest(unittest.TestCase):
    """Docker is replaced: `docker` below plays a container that makes one commit."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.root = Path(temporary.name).resolve()
        project = self.root / "project"
        (project / "docs/runs/a").mkdir(parents=True)
        os.chdir(project)
        for name in ("run-brief.md", "state.md"):
            Path("docs/runs/a", name).write_text("x")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.org")
        self.git("add", ".")
        self.git("commit", "-qm", "start")
        self.git("switch", "-qc", "run/a")
        self.calls, self.container, self.code, self.commits, self.copies = [], None, 0, True, True

    def git(self, *arguments, folder="."):
        return subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def docker(self, *arguments, **_):
        self.calls.append(arguments)
        code, output = 0, ""
        if arguments[0] == "inspect":
            code, output = (0, self.container) if self.container else (1, "")
        elif arguments[0] == "build":
            output = "image-id"
            context = Path(arguments[-1])
            self.built = {path.relative_to(context).as_posix() for path in context.rglob("*") if path.is_file()}
        elif arguments[0] == "run":
            self.container, code = "false", self.code
        elif arguments[0] == "cp":
            self.work_in_container(Path(arguments[-1]))
            code = 0 if self.copies else 1
        elif arguments[0] == "rm":
            self.container = None
        return subprocess.CompletedProcess(arguments, code, output)

    def work_in_container(self, out):
        if not self.commits:
            return
        clone = self.root / "clone"
        self.git("clone", "-q", "--branch", "run/a", str(out.parent / "in/project.bundle"), str(clone))
        self.git("-c", "user.name=T", "-c", "user.email=t@example.org", "commit", "-qm", "unit", "--allow-empty", folder=clone)
        self.git("bundle", "create", "-q", str(out / "result.bundle"), "origin/run/a..run/a", folder=clone)
        (out / "run.log").write_text("line\n")
        (out / "uncommitted.patch").write_text("")

    def start(self, *arguments, login=LOGIN):
        output = io.StringIO()
        clean = {key: value for key, value in os.environ.items() if key not in run_isolated.LOGIN}
        with mock.patch.object(run_isolated, "docker", self.docker), mock.patch.dict(os.environ, {**clean, **login}, clear=True):
            with mock.patch.object(run_isolated, "harness_version", lambda: "1.2.3"):
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    code = run_isolated.main(["docs/runs/a", *arguments])
        return code, output.getvalue()

    def command(self):
        return next(call for call in self.calls if call[0] == "run")

    def test_the_commits_come_back_and_nothing_is_left(self):
        code, text = self.start("--check", "true")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "unit")
        self.assertIn("1 new commit(s) are on the branch run/a", text)
        self.assertEqual(Path(".git/run_units/a.log").read_text(), "line\n")
        self.assertIsNone(self.container)
        self.assertEqual(self.start("--collect")[0], 2)

    def test_the_container_gets_no_login_of_git_and_no_folder_of_the_project(self):
        self.start("--check", "true", "--allow-host", "pypi.org", "--by-group")
        command = self.command()
        self.assertNotIn("secret-value", json.dumps(command))
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", command)
        (mount,) = [command[place + 1] for place, part in enumerate(command) if part == "-v"]
        self.assertTrue(mount.endswith(":/in:ro"))
        self.assertIn("ALLOW=api.anthropic.com platform.claude.com pypi.org", command)
        self.assertEqual(command[-6:], ("image-id", "docs/runs/a", "--check", "true", "--by-group", "--wait-at-limit"))
        self.assertIn("plugin/hooks/hooks.json", self.built)

    def test_a_branch_that_moved_is_not_changed(self):
        original = self.work_in_container

        def moved(out):
            original(out)
            self.git("commit", "-qm", "mine", "--allow-empty")

        with mock.patch.object(self, "work_in_container", moved):
            code, text = self.start("--check", "true")
        self.assertEqual(code, 2)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "mine")
        self.assertEqual(self.git("log", "-1", "--format=%s", "refs/isolated/a"), "unit")
        self.assertIn("refs/isolated/a", text)
        self.assertIn("not collected yet", self.start("--check", "true")[1])
        self.git("merge", "-q", "-m", "both", "refs/isolated/a")
        self.assertEqual(self.start("--collect")[0], 0)

    def result(self, change, *references):
        """Let the container return what `change` does in its clone."""

        def work(out):
            clone = self.root / "clone"
            self.git("clone", "-q", "--branch", "run/a", str(out.parent / "in/project.bundle"), str(clone))
            self.git("config", "user.name", "T", folder=clone)
            self.git("config", "user.email", "t@example.org", folder=clone)
            change(clone)
            self.git("bundle", "create", "-q", str(out / "result.bundle"), *references, "^origin/run/a", folder=clone)

        return mock.patch.object(self, "work_in_container", work)

    def test_a_failed_copy_keeps_the_container(self):
        self.commits = self.copies = False
        code, text = self.start("--check", "true")
        self.assertEqual((code, self.container), (2, "false"), text)
        self.commits = self.copies = True
        self.assertEqual(self.start("--collect")[0], 0)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "unit")

    def test_a_hook_from_the_container_does_not_run(self):
        self.git("config", "core.hooksPath", ".hooks")

        def change(clone):
            (clone / ".hooks").mkdir()
            (clone / ".hooks/post-merge").write_bytes(b"#!/bin/sh\ntouch hook-ran\n")
            self.git("add", ".", folder=clone)
            self.git("update-index", "--chmod=+x", ".hooks/post-merge", folder=clone)
            self.git("commit", "-qm", "hook", folder=clone)

        with self.result(change, "run/a", "HEAD"):
            code, text = self.start("--check", "true")
        self.assertEqual((code, self.git("log", "-1", "--format=%s")), (0, "hook"), text)
        self.assertFalse(Path("hook-ran").exists())

    def test_commits_outside_the_branch_are_kept(self):
        def change(clone):
            self.git("switch", "-qc", "other", folder=clone)
            self.git("commit", "-qm", "outside", "--allow-empty", folder=clone)

        with self.result(change, "run/a", "HEAD"):
            text = self.start("--check", "true")[1]
        self.assertIn("left the branch", text)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "start")
        self.assertEqual(self.git("log", "-1", "--format=%s", "refs/isolated/a-other"), "outside")

    def test_a_branch_that_is_not_open_gets_the_commits(self):
        original = self.work_in_container

        def moved(out):
            original(out)
            self.git("switch", "-q", "main")

        with mock.patch.object(self, "work_in_container", moved):
            self.assertEqual(self.start("--check", "true")[0], 0)
        self.assertEqual(self.git("log", "-1", "--format=%s", "run/a"), "unit")
        self.assertEqual(self.git("log", "-1", "--format=%s", "main"), "start")

    def test_uncommitted_changes_are_kept_until_the_user_removes_them(self):
        def work(out):
            (out / "uncommitted.patch").write_text("change")

        with mock.patch.object(self, "work_in_container", work):
            self.assertIn("uncommitted.patch", self.start("--check", "true")[1])
        patch = Path(".git/run_isolated/a/out/uncommitted.patch")
        self.assertEqual(self.start("--check", "true")[0], 2)
        self.assertEqual(patch.read_text(), "change")
        patch.unlink()
        self.assertEqual(self.start("--check", "true")[0], 0)

    def test_two_clones_with_the_same_name_have_different_containers(self):
        first = run_isolated.names("docs/runs/a")[1]
        self.git("clone", "-q", ".", str(self.root / "second/project"))
        os.chdir(self.root / "second/project")
        self.assertNotEqual(run_isolated.names("docs/runs/a")[1], first)
        os.chdir(self.root)

    @unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "needs bash")
    def test_a_failed_save_keeps_the_earlier_result(self):
        text = (ROOT / "tools/container/entrypoint.sh").read_text(encoding="utf-8")
        save = re.search(r"^save\(\) \{.*?^\}", text, re.M | re.S).group()
        save = save.replace("/work/project", str(self.root / "project")).replace("/out/", f"{self.root}/")
        script = f"""set -euo pipefail
as_agent() {{ "$@"; }}
{save}
START=$(git rev-parse HEAD) BRANCH=run/a
git commit -qm unit --allow-empty; save
git reset -q --hard "$START"; git switch -q main; save || true"""
        subprocess.run(["bash", "-c", script], check=True, capture_output=True)
        self.assertIn("refs/heads/run/a", self.git("bundle", "list-heads", str(self.root / "result.bundle")))

    def test_does_not_start(self):
        self.assertEqual(self.start("--check", "true", login={})[0], 2)
        self.container = "true"
        self.assertEqual(self.start("--check", "true")[0], 2)
        self.assertIn("still running", self.start("--collect")[1])
        self.container = None
        Path("file").write_text("x")
        self.assertEqual(self.start("--check", "true")[0], 2)
        self.assertFalse([call for call in self.calls if call[0] == "run"])

    def test_exit_codes_and_a_dry_run_without_login(self):
        self.commits = False
        self.code = 4
        self.assertEqual(self.start("--check", "true")[0], 4)
        self.code = 125
        self.assertEqual(self.start("--check", "true")[0], 2)
        self.code, self.calls = 0, []
        code, text = self.start("--check", "true", "--dry-run", login={})
        self.assertEqual(code, 0)
        self.assertIn("no commit", text)
        self.assertNotIn("--wait-at-limit", self.command())


if __name__ == "__main__":
    unittest.main()
