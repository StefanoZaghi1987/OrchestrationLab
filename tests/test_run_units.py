"""Tests with a false claude command: no model is called."""

import contextlib
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))
import run_units

# Does one step of a list for each call: "done", "finished", "blocked", "lie", "dirty",
# "error", "broken", "sleep", "unreviewed", "blocked_unreviewed".
FAKE = """
import json, pathlib, subprocess, sys, time
sys.stdin.read()
steps = pathlib.Path(sys.argv[1])
step, *rest = steps.read_text().split()
steps.write_text(" ".join(rest))
if step == "sleep":
    time.sleep(60)
if step in ("done", "finished", "blocked", "broken", "unreviewed", "blocked_unreviewed"):
    with open("work.txt", "a") as work:
        work.write("BAD" if step == "broken" else "x")
    subprocess.run(["git", "add", "."], check=True)
    subprocess.run(["git", "commit", "-qm", step], check=True)
if step == "reset":
    subprocess.run(["git", "reset", "-q", "--hard", "HEAD~1"], check=True)
if step == "branch":
    subprocess.run(["git", "checkout", "-qb", "elsewhere"], check=True)
if step == "dirty":
    pathlib.Path("left.txt").touch()
status = {"finished": "plan_finished", "blocked": "blocked", "blocked_unreviewed": "blocked"}.get(step, "unit_done")
answer = {"status": status, "unit": "1", "note": "n",
          "review": "missing" if "unreviewed" in step else "not_asked"}
print(json.dumps({"is_error": step == "error", "result": "rate limit", "subtype": "success",
                  "total_cost_usd": 0.5, "session_id": "abc", "structured_output": answer}))
"""
CHECK = f'"{sys.executable}" check.py'


class RunUnitsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.steps, fake, project = root / "steps", root / "fake.py", root / "project"
        fake.write_text(FAKE)
        (project / "docs/runs/a").mkdir(parents=True)
        for name in ("run-brief.md", "state.md"):
            (project / "docs/runs/a" / name).touch()
        (project / "work.txt").touch()
        (project / "check.py").write_text("import sys; sys.exit('BAD' in open('work.txt').read())")
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(project)
        for key in ("AUTHOR", "COMMITTER"):
            os.environ[f"GIT_{key}_NAME"], os.environ[f"GIT_{key}_EMAIL"] = "t", "t@example.org"
        self.git("init", "-q")
        self.git("checkout", "-qb", "feat")
        self.git("add", ".")
        self.git("commit", "-qm", "start")
        command = mock.patch.object(run_units, "session_command", lambda _: [sys.executable, str(fake), str(self.steps)])
        command.start()
        self.addCleanup(command.stop)

    def git(self, *arguments):
        subprocess.run(["git", *arguments], check=True)

    def run_steps(self, steps, *more):
        self.steps.write_text(steps)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = run_units.main(["docs/runs/a", "--check", CHECK, *more])
        return code, out.getvalue() + err.getvalue(), self.steps.read_text().split()

    def test_goes_on_until_the_plan_is_finished(self):
        code, text, left = self.run_steps("done finished done")
        self.assertEqual((code, left), (0, ["done"]))
        self.assertIn("1.00 in total", text)

    def test_stops_at_a_question_and_at_the_limit_of_units(self):
        self.assertEqual(self.run_steps("blocked done")[::2], (3, ["done"]))
        self.assertEqual(self.run_steps("done done done", "--units", "2")[::2], (4, ["done"]))

    def test_does_not_trust_the_word_of_the_agent(self):
        for step, reason in (("lie", "no new commit"), ("error", "rate limit"), ("broken", "check does not pass")):
            with self.subTest(step=step):
                code, text, left = self.run_steps(f"{step} done")
                self.assertEqual((code, left), (1, ["done"]))
                self.assertIn(reason, text)

    def test_stops_when_the_session_removes_commits_or_leaves_the_branch(self):
        self.assertEqual(self.run_steps("done", "--units", "1")[0], 4)
        for step, reason in (("reset", "removed earlier commits"), ("branch", "left the branch")):
            with self.subTest(step=step):
                code, text, left = self.run_steps(f"{step} done")
                self.assertEqual((code, left), (1, ["done"]))
                self.assertIn(reason, text)

    def test_stops_when_a_review_is_missing(self):
        code, text, left = self.run_steps("unreviewed done")
        self.assertEqual((code, left), (1, ["done"]))
        self.assertIn("asks for a review", text)
        code, text, left = self.run_steps("blocked_unreviewed done")
        self.assertEqual((code, left), (3, ["done"]))
        self.assertIn("asks for a review", text)

    def test_keeps_a_log_that_git_does_not_see(self):
        self.run_steps("done error")
        log = Path(".git/run_units/a.log").read_text(encoding="utf-8")
        for text in ("Session 2", "0.50 USD", "session abc", "Stopped. The session ended"):
            self.assertIn(text, log)
        status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout
        self.assertEqual(status, "")

    def test_a_check_that_changes_files_stops_before_the_first_session(self):
        code, text, left = self.run_steps("done", "--check", "echo x> report.txt")
        self.assertEqual((code, left), (1, ["done"]))
        self.assertIn("The check changes files", text)

    @unittest.skipIf(os.name == "nt", "signals of Linux and macOS")
    def test_a_closed_terminal_also_ends_the_session(self):
        for name in ("SIGTERM", "SIGHUP"):
            with self.subTest(signal=name):
                child = f"import time, pathlib; pathlib.Path('started').touch(); time.sleep(3); pathlib.Path('{name}').touch()"
                code = (
                    f"import signal, sys; sys.path.insert(0, {str(TOOLS)!r}); import run_units; "
                    f"signal.signal(signal.{name}, run_units.stop_with_children); "
                    f"run_units.run_limited([sys.executable, '-c', {child!r}], 60)"
                )
                driver = subprocess.Popen([sys.executable, "-c", code])
                while not Path("started").exists():
                    time.sleep(0.05)
                Path("started").unlink()
                driver.send_signal(getattr(signal, name))
                self.assertEqual(driver.wait(10), 128 + getattr(signal, name))
                time.sleep(3.5)
                self.assertFalse(Path(name).exists())

    def test_stops_when_changes_are_not_committed(self):
        self.assertEqual(self.run_steps("dirty done")[::2], (1, ["done"]))
        code, text, left = self.run_steps("done")
        self.assertEqual((code, left), (2, ["done"]))
        self.assertIn("uncommitted", text)

    def test_time_limit_stops_the_session(self):
        start = time.monotonic()
        self.assertEqual(self.run_steps("sleep done", "--minutes", "0.05")[0], 4)
        self.assertLess(time.monotonic() - start, 30)

    def test_does_not_start_on_the_main_branch_or_without_the_run_files(self):
        self.git("branch", "-M", "main")
        self.assertEqual(self.run_steps("done")[::2], (2, ["done"]))
        self.git("checkout", "-qb", "other")
        self.git("rm", "-q", "docs/runs/a/state.md")
        self.assertEqual(self.run_steps("done")[::2], (2, ["done"]))


class CommandTest(unittest.TestCase):
    def test_reads_the_result_with_and_without_the_verbose_setting(self):
        result = {"is_error": False, "total_cost_usd": 1, "session_id": "s",
                  "structured_output": {"status": "blocked"}}
        for output in (result, [{"type": "system"}, result]):
            self.assertEqual(run_units.read_answer(0, json.dumps(output)), ({"status": "blocked"}, 1, "s"))
        for output in ("", "[]", "no JSON"):
            with self.assertRaises(run_units.Stop):
                run_units.read_answer(0, output)

    def test_a_closed_terminal_does_not_lose_the_log(self):
        with tempfile.TemporaryDirectory() as folder:
            log, closed = Path(folder) / "a.log", mock.Mock()
            closed.write.side_effect = OSError
            run_units.say("Stopped.", log, closed)
            self.assertIn("Stopped.", log.read_text(encoding="utf-8"))

    def test_command_never_skips_permissions(self):
        options = mock.Mock(permission_mode="auto", turns=5, budget=1.0, model=None)
        with mock.patch.object(run_units.shutil, "which", return_value="claude"):
            command = run_units.session_command(options)
        self.assertEqual(json.loads(command[command.index("--json-schema") + 1]), run_units.ANSWER)
        self.assertEqual(command[command.index("--permission-prompts") + 1], "none")
        self.assertNotIn("bypass", " ".join(command))


if __name__ == "__main__":
    unittest.main()
