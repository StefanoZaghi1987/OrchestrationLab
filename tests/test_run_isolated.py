import contextlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import git_maintenance  # noqa: E402
import engines  # noqa: E402
import run_isolated  # noqa: E402
from run_units import Stop  # noqa: E402

LOGIN = {"CLAUDE_CODE_OAUTH_TOKEN": "secret-value"}
KEPT = "The results cannot be copied. The boundary {} is kept: use --collect again."


class FakeEngine:
    """The seven operations of the contract. Its boundary makes one commit and ends."""

    DEFAULT_BASE = "fake:base"
    program = "fake"

    def __init__(self, test):
        self.test = test
        self.selected = []
        self.exists = None  # None: there is no boundary. "false": it ended. "true": it runs.
        self.code, self.commits, self.copies, self.remove_fails, self.started = 0, True, True, False, 0
        self.name, self.base, self.version, self.values, self.stream, self.arguments = None, None, None, None, None, None
        self.in_awake = []
        self.taken, self.files = 0, None
        self.start_interrupts, self.stop_fails = False, False

    def build(self, base, version):
        self.base, self.version = base, version
        return f"image-id-{version}"

    def start(self, name, image, values, arguments, stream):
        self.name, self.values, self.arguments = name, values, tuple(arguments)
        self.stream = b"".join(stream)
        self.in_awake.append(bool(self.test.awake_open))
        self.started += 1
        self.files = sorted(part.name for part in self.test.exchange().iterdir() if part.is_file())
        if self.start_interrupts:
            self.exists = "true"  # The interrupt arrives while the boundary still runs.
            raise KeyboardInterrupt
        self.exists = "false"  # The boundary ran and ended; its files stay until take and remove.
        return 2 if self.code in (125, 126, 127) else self.code  # The contract of start, as the real engines give it.

    def running(self, name):
        return {"true": True, "false": False, None: None}[self.exists]

    def stop(self, name):
        if self.stop_fails:
            raise Stop(2, f"The boundary {name} could not be stopped.")
        self.exists = "false"

    def take(self, name, folder):
        self.taken += 1
        self.in_awake.append(bool(self.test.awake_open))
        if not self.copies:
            raise Stop(2, KEPT.format(name))
        self.test.work_in_container(folder)

    def remove(self, name):
        if self.remove_fails:
            raise Stop(2, f"The boundary {name} could not be removed.")
        self.exists = None

    def log(self, name):
        return None if self.exists is None else f"{self.program} logs {name}"


class RunIsolatedTest(unittest.TestCase):
    """The engine is replaced: FakeEngine plays a boundary that makes one commit."""

    def setUp(self):
        git_maintenance.quiet(self)  # Git starts no background maintenance in the temporary repository.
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
        self.awake_open = 0
        self.engine = FakeEngine(self)

    def git(self, *arguments, folder="."):
        return subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def work_in_container(self, out):
        if not self.engine.commits:
            return
        with tempfile.TemporaryDirectory() as scratch:  # Each take has its own clone, so a take never meets the last one.
            clone = Path(scratch) / "clone"
            self.git("clone", "-q", "--branch", "run/a", str(out.parent / "in/project.bundle"), str(clone))
            self.git("-c", "user.name=T", "-c", "user.email=t@example.org", "commit", "-qm", "unit", "--allow-empty", folder=clone)
            self.git("bundle", "create", "-q", str(out / "result.bundle"), "origin/run/a..run/a", folder=clone)
        (out / "run.log").write_text("line\n")
        (out / "uncommitted.patch").write_text("")

    def select(self, name):
        if name not in engines.ENGINES:
            return engines.select(name)  # An unknown engine gives the real message, also here.
        self.engine.selected.append(name)
        return self.engine

    @contextlib.contextmanager
    def record_awake(self):
        self.awake_open += 1
        try:
            yield
        finally:
            self.awake_open -= 1

    def start(self, *arguments, login=LOGIN, folder="docs/runs/a"):
        output = io.StringIO()
        clean = {key: value for key, value in os.environ.items() if key not in run_isolated.LOGIN}
        with mock.patch.object(run_isolated, "select", self.select), mock.patch.dict(os.environ, {**git_maintenance.SETTINGS, **clean, **login}, clear=True):
            with mock.patch.object(run_isolated, "awake", self.record_awake), mock.patch.object(run_isolated, "harness_version", lambda: "1.2.3"):
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    try:
                        code = run_isolated.main([folder, *arguments])
                    except BaseException as interrupt:  # An interrupt leaves main as it is: its messages stay in the output.
                        code = interrupt
        return code, output.getvalue()

    def exchange(self):
        return next(Path(".git/run_isolated").glob("a-" + "?" * 8))

    def ref(self):
        return f"refs/isolated/{self.exchange().name}"

    def test_the_commits_come_back_and_nothing_is_left(self):
        code, text = self.start("--check", "true")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "unit")
        self.assertIn("1 new commit(s) are on the branch run/a", text)
        self.assertEqual(Path(".git/run_units/a.log").read_text(), "line\n")
        self.assertIsNone(self.engine.exists)
        self.assertEqual(self.start("--collect")[0], 2)

    def test_the_boundary_gets_the_settings_and_no_login_of_git(self):
        code, text = self.start("--check", "true", "--allow-host", "pypi.org", "--by-group")
        self.assertEqual(code, 0, text)
        self.assertEqual(
            self.engine.values,
            {
                "BRANCH": "run/a",
                "ALLOW": "api.anthropic.com platform.claude.com pypi.org",
                "PREPARE": "",
                "DISABLE_AUTOUPDATER": "1",
                "DISABLE_TELEMETRY": "1",
                "DISABLE_ERROR_REPORTING": "1",
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "test@example.org",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "test@example.org",
            },
        )
        self.assertNotIn("secret-value", json.dumps(self.engine.values))
        self.assertEqual(
            self.engine.stream, b"CLAUDE_CODE_OAUTH_TOKEN=secret-value\n\n" + (self.exchange() / "in/project.bundle").read_bytes()
        )
        self.assertEqual(self.engine.arguments, ("docs/runs/a", "--check", "true", "--by-group", "--wait-at-limit"))
        self.assertEqual(self.engine.base, "fake:base")

    def test_a_name_holds_only_letters_digits_and_dashes_and_63_characters(self):
        def places(project, folder, machine="this"):
            def from_git(*arguments):
                return str(self.root / project / ("" if "--show-toplevel" in arguments else ".git"))

            with mock.patch.object(run_isolated, "git", from_git), mock.patch.object(run_isolated, "machine", lambda: machine):
                return run_isolated.names(folder)

        def name(project, folder, machine="this"):
            return places(project, folder, machine)[1]

        strange = name("my.project", "docs/runs/a_b c")
        self.assertTrue(re.fullmatch(r"[A-Za-z0-9-]+", strange), strange)
        accented = name("my.project", "docs/runs/café")
        self.assertTrue(re.fullmatch(r"[A-Za-z0-9-]+", accented), accented)
        long = name("my.project", "docs/runs/" + "x" * 80)
        self.assertLessEqual(len(long), 63)
        self.assertFalse(long.endswith("-"))
        cut_one, cut_two = name("p", "docs/runs/" + "y" * 30 + "1"), name("p", "docs/runs/" + "y" * 30 + "2")
        self.assertNotEqual(cut_one, cut_two)
        self.assertNotEqual(name("p", "docs/runs/a", machine="other"), name("p", "docs/runs/a"))
        self.assertTrue(name("_", "docs/runs/a").startswith("plan-run-project-"))
        for folder in ("_", "--"):
            exchange, boundary = places("my.project", "docs/runs/" + folder)
            self.assertTrue(re.fullmatch(r"[A-Za-z0-9-]+", boundary), boundary)
            self.assertTrue(re.fullmatch(r".*/run_isolated/run-[0-9a-f]{8}", exchange.as_posix()), exchange.as_posix())

    def test_a_folder_on_another_drive_stops_with_a_message(self):
        with mock.patch.object(run_isolated.os.path, "relpath", side_effect=ValueError("other drive")):
            with self.assertRaises(Stop) as raised:
                run_isolated.names("docs/runs/a")
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("inside the project", str(raised.exception))

    def test_two_worktrees_of_one_repository_have_two_places(self):
        first = run_isolated.names("docs/runs/a")
        self.git("worktree", "add", "-b", "run/linked", str(self.root / "linked"))
        os.chdir(self.root / "linked")
        second = run_isolated.names("docs/runs/a")
        self.assertNotEqual(first[0], second[0])
        self.assertNotEqual(first[1], second[1])

    def test_two_folders_with_the_same_name_have_two_places(self):
        first = run_isolated.names("docs/runs/a")
        Path("docs/other").mkdir()
        second = run_isolated.names("docs/other/a")
        self.assertNotEqual(first[0], second[0])
        self.assertNotEqual(first[1], second[1])

    def test_a_folder_written_differently_has_the_same_place(self):
        one = run_isolated.names("docs/runs/a")
        self.assertEqual(one, run_isolated.names("docs/./runs/a"))
        self.assertEqual(one, run_isolated.names("docs/runs/../runs/a"))
        if os.name == "nt":
            self.assertEqual(one, run_isolated.names("docs\\runs\\A"))

    def test_a_folder_with_backslashes_or_a_trailing_slash_is_one_run(self):
        self.assertEqual(self.start("--check", "true")[0], 0)
        first = self.engine.name
        code, text = self.start("--check", "true", folder="docs\\runs\\a\\")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.engine.name, first)
        self.assertEqual(self.engine.arguments[0], "docs/runs/a")

    def test_the_exchange_folder_holds_the_engine_and_the_name(self):
        self.start("--check", "true")
        exchange = self.exchange()
        self.assertEqual((exchange / "branch").read_text(encoding="utf-8"), "run/a")
        self.assertEqual((exchange / "engine").read_text(encoding="utf-8"), "docker")
        self.assertEqual((exchange / "name").read_text(encoding="utf-8"), self.engine.name)

    def test_collect_reads_the_engine_and_the_name_from_the_folder(self):
        self.engine.remove_fails = True  # The boundary stays, so that a second collect can read the folder.
        self.start("--check", "true")
        exchange = self.exchange()
        self.assertEqual(self.engine.selected, ["docker"])
        (exchange / "engine").write_text("podman", encoding="utf-8")
        self.engine.remove_fails, self.engine.commits = False, False
        self.assertEqual(self.start("--collect")[0], 0)
        self.assertEqual(self.engine.selected, ["docker", "podman"])
        (exchange / "engine").unlink()
        self.engine.exists = "false"
        self.start("--collect")
        self.assertEqual(self.engine.selected, ["docker", "podman", "docker"])
        (exchange / "name").unlink()
        code, text = self.start("--collect")
        self.assertEqual(code, 2)
        self.assertIn("earlier version", text)

    def test_the_engine_file_is_read_without_its_ends(self):
        self.engine.remove_fails = True  # The boundary stays, so that --collect reads the folder again.
        self.start("--check", "true")
        (self.exchange() / "engine").write_text("podman\n", encoding="utf-8")
        self.engine.remove_fails, self.engine.commits = False, False
        self.assertEqual(self.start("--collect")[0], 0)
        self.assertEqual(self.engine.selected, ["docker", "podman"])

    def test_an_unknown_engine_in_the_file_stops_with_its_message(self):
        self.engine.remove_fails = True
        self.start("--check", "true")
        (self.exchange() / "engine").write_text("lxd\n", encoding="utf-8")
        self.engine.remove_fails, self.engine.commits = False, False
        code, text = self.start("--collect")
        self.assertEqual(code, 2)
        self.assertIn("Unknown engine lxd. The engines are: docker, podman.", text)

    def test_the_files_are_written_before_the_boundary_starts(self):
        self.start("--check", "true")
        self.assertEqual(self.engine.files, ["branch", "engine", "name"])

    def test_a_branch_that_moved_is_not_changed(self):
        original = self.work_in_container

        def moved(out):
            original(out)
            self.git("commit", "-qm", "mine", "--allow-empty")

        with mock.patch.object(self, "work_in_container", moved):
            code, text = self.start("--check", "true")
        self.assertEqual(code, 2)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "mine")
        self.assertEqual(self.git("log", "-1", "--format=%s", self.ref()), "unit")
        self.assertIn(self.ref(), text)
        self.assertIn("Not possible to fast-forward", text)  # The message ends with the error of Git.
        self.assertIn("not collected yet", self.start("--check", "true")[1])
        self.git("merge", "-q", "-m", "both", self.ref())
        self.assertEqual(self.start("--collect")[0], 0)

    def test_a_branch_in_another_worktree_names_the_error_of_git(self):
        original = self.work_in_container

        def moved(out):
            original(out)
            self.git("switch", "-q", "main")
            self.git("worktree", "add", str(self.root / "other"), "run/a")

        with mock.patch.object(self, "work_in_container", moved):
            code, text = self.start("--check", "true")
        self.assertEqual(code, 2, text)
        self.assertIn("The branch run/a moved, or it has local changes.", text)
        self.assertIn("git fetch failed", text)  # The message ends with the error of Git.
        self.assertIn("checked out", text)

    def test_a_file_left_in_out_stops_the_next_start(self):
        self.start("--check", "true")
        (self.exchange() / "out/run.log").write_text("left\n", encoding="utf-8")  # A collect interrupted after the copy.
        code, text = self.start("--check", "true")
        self.assertEqual(code, 2, text)
        self.assertIn("not collected yet", text)
        self.assertEqual(self.engine.started, 1)  # The run did not start again.
        self.assertTrue((self.exchange() / "out/run.log").is_file())  # The log of the run is not lost.

    def test_a_collect_empties_out_also_of_the_rests_of_a_killed_save(self):
        def killed(out):
            (out / "result.tmp").write_text("save")  # A save killed between its write and its mv.
            (out / ".rest").write_text("copy")  # The guard sees it; a search of visible names only does not.
            (out / "uncommitted.patch").write_text("change")

        with mock.patch.object(self, "work_in_container", killed):
            code, text = self.start("--check", "true")
        self.assertEqual(code, 0, text)
        out = self.exchange() / "out"
        self.assertEqual([part.name for part in out.iterdir()], ["uncommitted.patch"])
        self.assertEqual(self.start("--check", "true")[0], 2)  # The patch still waits for the user.
        (out / "uncommitted.patch").unlink()
        self.assertEqual(self.start("--check", "true")[0], 0)
        self.assertEqual(self.engine.started, 2)

    def test_a_collect_cleans_a_rest_when_the_boundary_is_gone(self):
        self.engine.commits = False
        self.assertEqual(self.start("--check", "true")[0], 0)
        (self.exchange() / "out/.rest").write_text("copy")
        code, text = self.start("--collect")
        self.assertEqual(code, 0, text)
        self.assertIn("no commit", text)
        self.assertFalse(any((self.exchange() / "out").iterdir()))

    def test_an_empty_log_of_a_dry_run_does_not_block_the_folder(self):
        def work(out):
            (out / "run.log").write_text("")  # The boundary writes the log of the run also in a dry run: empty.

        with mock.patch.object(self, "work_in_container", work):
            self.assertEqual(self.start("--check", "true", "--dry-run")[0], 0)
        self.assertFalse((self.exchange() / "out/run.log").is_file())
        self.assertEqual(self.start("--check", "true", "--dry-run")[0], 0)
        self.assertEqual(self.engine.started, 2)

    def test_a_collect_without_the_file_branch_stops_with_a_message(self):
        original = self.work_in_container

        def moved(out):
            original(out)
            self.git("commit", "-qm", "mine", "--allow-empty")

        with mock.patch.object(self, "work_in_container", moved):
            self.assertEqual(self.start("--check", "true")[0], 2)  # The branch moved, so the bundle stays in out/.
        (self.exchange() / "branch").unlink()
        code, text = self.start("--collect")
        self.assertEqual(code, 2, text)
        self.assertIn("no file branch", text)

    def test_a_version_with_other_characters_stops_before_the_build(self):
        code, text = self.start("--check", "true", "--version", "1.2.3; curl evil")
        self.assertEqual(code, 2, text)
        self.assertIn("letters, digits, dots, dashes, underscores and plus signs", text)
        self.assertIsNone(self.engine.base)  # The run stops before the image is built.
        self.assertEqual(self.engine.started, 0)
        code, text = self.start("--check", "true", "--version", "2.1.7+build_1-x")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.engine.version, "2.1.7+build_1-x")

    def test_the_version_of_the_harness_comes_from_the_program_or_is_latest(self):
        with mock.patch.object(run_isolated.shutil, "which", lambda name: "claude-command"):
            with mock.patch.object(run_isolated.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess((), 0, "2.1.7 (Claude Code)", "")):
                self.assertEqual(run_isolated.harness_version(), "2.1.7")
        with mock.patch.object(run_isolated.shutil, "which", lambda name: None):
            self.assertEqual(run_isolated.harness_version(), "latest")

    def test_the_check_can_come_with_an_equal_sign(self):
        code, text = self.start("--check=true")
        self.assertEqual(code, 0, text)
        self.assertIn("--check=true", self.engine.arguments)

    def result(self, change, *references):
        """Let the boundary return what `change` does in its clone."""

        def work(out):
            clone = self.root / "clone"
            self.git("clone", "-q", "--branch", "run/a", str(out.parent / "in/project.bundle"), str(clone))
            self.git("config", "user.name", "T", folder=clone)
            self.git("config", "user.email", "t@example.org", folder=clone)
            change(clone)
            self.git("bundle", "create", "-q", str(out / "result.bundle"), *references, "^origin/run/a", folder=clone)

        return mock.patch.object(self, "work_in_container", work)

    def test_a_failed_copy_keeps_the_boundary(self):
        self.engine.commits = self.engine.copies = False
        code, text = self.start("--check", "true")
        self.assertEqual((code, self.engine.exists), (2, "false"), text)
        self.engine.commits = self.engine.copies = True
        self.assertEqual(self.start("--collect")[0], 0)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "unit")

    def test_a_removal_that_fails_does_not_lose_the_commits(self):
        self.engine.remove_fails = True
        code, text = self.start("--check", "true")
        self.assertEqual(code, 0, text)
        self.assertIn("could not be removed", text)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "unit")

    def test_a_hook_from_the_boundary_does_not_run(self):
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
        self.assertEqual(self.git("log", "-1", "--format=%s", f"{self.ref()}-other"), "outside")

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
        patch = self.exchange() / "out/uncommitted.patch"
        self.assertEqual(self.start("--check", "true")[0], 2)
        self.assertEqual(patch.read_text(), "change")
        patch.unlink()
        self.assertEqual(self.start("--check", "true")[0], 0)

    def test_two_clones_with_the_same_name_have_different_boundaries(self):
        first = run_isolated.names("docs/runs/a")[1]
        self.git("clone", "-q", ".", str(self.root / "second/project"))
        os.chdir(self.root / "second/project")
        self.assertNotEqual(run_isolated.names("docs/runs/a")[1], first)
        os.chdir(self.root)

    def test_the_computer_stays_awake_during_the_start_and_the_collect(self):
        self.start("--check", "true")
        self.assertEqual(self.engine.in_awake, [True, True])

    def test_the_engine_that_does_not_answer_gives_two(self):
        self.start("--check", "true")
        self.engine.exists = None
        code, text = self.start("--collect")
        self.assertEqual(code, 2)
        self.assertIn("the engine does not run", text)

    def test_an_interrupt_stops_the_boundary_before_it_collects(self):
        self.engine.start_interrupts = True
        code, text = self.start("--check", "true")
        self.assertIsInstance(code, KeyboardInterrupt)
        self.assertEqual(self.engine.taken, 1)  # The collect ran after the stop.
        self.assertNotIn("still running", text)
        self.assertIsNone(self.engine.exists)  # The stop and the collect ended the boundary.

    def test_an_interrupt_still_collects_when_the_end_fails(self):
        self.engine.start_interrupts = True
        self.engine.stop_fails = True
        code, text = self.start("--check", "true")
        self.assertIsInstance(code, KeyboardInterrupt)
        self.assertIn("could not be stopped", text)
        self.assertIn("still running", text)  # The boundary still runs: the collect can say only that.
        self.assertEqual(self.engine.taken, 0)
        self.engine.exists = None  # The boundary of the first try was removed by hand, so a start is allowed again.
        self.engine.stop_fails, self.engine.copies = False, False
        code, text = self.start("--check", "true")
        self.assertIsInstance(code, KeyboardInterrupt)
        self.assertIn(KEPT.format(self.engine.name), text)
        self.assertEqual(self.engine.taken, 1)

    def test_the_name_of_the_computer_has_a_fallback(self):
        with mock.patch.object(run_isolated.platform, "node", lambda: ""), mock.patch.object(run_isolated.socket, "gethostname", lambda: "spare"):
            self.assertEqual(run_isolated.machine(), "spare")
        with mock.patch.object(run_isolated.platform, "node", lambda: ""), mock.patch.object(run_isolated.socket, "gethostname", lambda: ""):
            self.assertEqual(run_isolated.machine(), "localhost")

    def test_the_signals_get_a_handler(self):
        numbers = [getattr(signal, name) for name in ("SIGINT", "SIGTERM", "SIGHUP", "SIGBREAK") if hasattr(signal, name)]
        saved = {number: signal.getsignal(number) for number in numbers}
        self.addCleanup(lambda: [signal.signal(number, handler) for number, handler in saved.items()])
        run_isolated.on_signals()
        for number in numbers:
            self.assertIs(signal.getsignal(number), run_isolated.stop_with_children, number)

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
        # The second save fails: its range is empty, so Git refuses the bundle. The earlier
        # result stays, and no temporary file takes its place.
        self.assertIn("refs/heads/run/a", self.git("bundle", "list-heads", str(self.root / "result.bundle")))
        self.assertFalse((self.root / "result.tmp").exists())

    def test_does_not_start(self):
        self.assertEqual(self.start("--check", "true", login={})[0], 2)
        Path("file").write_text("x")
        self.assertEqual(self.start("--check", "true")[0], 2)
        self.assertEqual(self.engine.started, 0)

    def test_a_boundary_that_still_runs_is_not_collected_and_not_started(self):
        self.start("--check", "true", "--dry-run")  # The exchange folder is written; the boundary ended.
        self.engine.exists = "true"
        self.assertEqual(self.start("--check", "true")[0], 2)
        self.assertIn("still running", self.start("--collect")[1])
        self.assertEqual(self.engine.started, 1)

    def test_a_start_stops_on_a_boundary_that_ended_and_copied_nothing(self):
        self.start("--check", "true", "--dry-run")  # The exchange folder is written; the boundary ended.
        self.engine.exists = "false"  # The boundary is still there, and nothing was copied from it.
        code, text = self.start("--check", "true")
        self.assertEqual(code, 2, text)
        self.assertIn("not collected yet", text)
        self.assertEqual(self.engine.started, 1)  # The run did not start on top of it.

    def test_exit_codes_and_a_dry_run_without_login(self):
        self.engine.commits = False
        self.engine.code = 4
        self.assertEqual(self.start("--check", "true")[0], 4)
        for bad in (125, 127):
            self.engine.code = bad
            self.assertEqual(self.start("--check", "true")[0], 2, bad)
        self.engine.code = 137
        self.assertEqual(self.start("--check", "true")[0], 137)
        self.engine.code, self.engine.exists = 0, None
        code, text = self.start("--check", "true", "--dry-run", login={})
        self.assertEqual(code, 0)
        self.assertIn("no commit", text)
        self.assertNotIn("--wait-at-limit", self.engine.arguments)

    def test_a_dry_run_sends_the_login_when_there_is_one(self):
        code, text = self.start("--check", "true", "--dry-run")
        self.assertEqual(code, 0, text)
        self.assertEqual(
            self.engine.stream, b"CLAUDE_CODE_OAUTH_TOKEN=secret-value\n\n" + (self.exchange() / "in/project.bundle").read_bytes()
        )
        self.assertNotIn("secret-value", text)

    def test_a_dry_run_without_login_sends_no_login(self):
        code, text = self.start("--check", "true", "--dry-run", login={})
        self.assertEqual(code, 0, text)
        self.assertEqual(self.engine.stream, b"\n" + (self.exchange() / "in/project.bundle").read_bytes())

    def test_the_bundle_is_given_in_parts_and_never_held_in_memory(self):
        bundle = run_isolated.names("docs/runs/a")[0] / "in/project.bundle"
        bundle.parent.mkdir(parents=True, exist_ok=True)
        bundle.write_bytes(b"x" * (2 * run_isolated.CHUNK + 1))
        parts = list(run_isolated.stream(bundle, {"CLAUDE_CODE_OAUTH_TOKEN": "secret-value"}))
        self.assertEqual(b"".join(parts), b"CLAUDE_CODE_OAUTH_TOKEN=secret-value\n\n" + bundle.read_bytes())
        self.assertGreater(len(parts), 3)
        self.assertTrue(all(len(part) <= run_isolated.CHUNK for part in parts[2:]))

    def test_a_value_with_a_line_break_or_a_nul_stops_before_the_build(self):
        for mark in ("\n", "\r", "\0"):
            with self.assertRaises(Stop) as raised:
                run_isolated.clean({"CLAUDE_CODE_OAUTH_TOKEN": f"value{mark}"})
            self.assertEqual(str(raised.exception), "The variable CLAUDE_CODE_OAUTH_TOKEN has a line break or a NUL character.")
            self.assertEqual(raised.exception.code, 2)
        code, text = self.start("--check", "true", login={"CLAUDE_CODE_OAUTH_TOKEN": "value\nmore"})
        self.assertEqual(code, 2, text)
        self.assertIn("The variable CLAUDE_CODE_OAUTH_TOKEN has a line break or a NUL character.", text)
        self.assertIsNone(self.engine.base)  # The run stops before the image is built.
        self.assertEqual(self.engine.started, 0)


if __name__ == "__main__":
    unittest.main()
