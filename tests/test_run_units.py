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
sys.path.insert(0, str(TOOLS.parent / "tests"))
import git_maintenance  # noqa: E402
import run_units

# Does one step of a list for each call: "done", "finished", "blocked", "lie", "dirty",
# "error", "broken", "sleep", "unreviewed", "blocked_unreviewed", "group" (two units), "overclaim".
FAKE = """
import json, pathlib, subprocess, sys, time
sys.stdin.read()
steps = pathlib.Path(sys.argv[1])
step, *rest = steps.read_text().split()
steps.write_text(" ".join(rest))
if step == "sleep":
    time.sleep(60)
if step in ("done", "finished", "blocked", "broken", "unreviewed", "blocked_unreviewed", "group", "overclaim"):
    with open("work.txt", "a") as work:
        work.write("BAD" if step == "broken" else "x")
    subprocess.run(["git", "add", "."], check=True)
    subprocess.run(["git", "commit", "-qm", step], check=True)
if step == "group":
    subprocess.run(["git", "commit", "-qm", "second", "--allow-empty"], check=True)
if step == "reset":
    subprocess.run(["git", "reset", "-q", "--hard", "HEAD~1"], check=True)
if step == "branch":
    subprocess.run(["git", "checkout", "-qb", "elsewhere"], check=True)
if step == "dirty":
    pathlib.Path("left.txt").touch()
status = {"finished": "plan_finished", "blocked": "blocked", "blocked_unreviewed": "blocked"}.get(step, "unit_done")
answer = {"status": status, "unit": "1", "note": "n",
          "units_done": 2 if step in ("group", "overclaim") else int(status == "unit_done"),
          "review": "missing" if "unreviewed" in step else "not_asked"}
print(json.dumps({"is_error": step == "error", "result": "rate limit", "subtype": "success",
                  "total_cost_usd": 0.5, "session_id": "abc", "structured_output": answer,
                  "permission_denials": [{"tool_name": "WebFetch"}] if step == "group" else []}))
"""
# With a backlog: "close" finishes the first task of the prompt, "all" each one, "ask" none,
# "claim" says so without closing it, "other" closes TASK-9.
FAKE_BACKLOG = """
import json, pathlib, re, subprocess, sys
found = re.findall(r"^- (TASK-[0-9.]+): .* [(](.+)[)]$", sys.stdin.read(), re.M)
steps = pathlib.Path(sys.argv[1])
step, *rest = steps.read_text().split()
steps.write_text(" ".join(rest))
with open("asked.txt", "a") as asked:
    asked.write(" ".join(name for name, _ in found) + "|")
close = {"close": found[:1], "all": found, "other": [("TASK-9", "backlog/tasks/task-9.md")]}.get(step, [])
subprocess.run(["git", "add", "."], check=True)
subprocess.run(["git", "commit", "-qm", "asked"], check=True)
for name, path in close:
    path = pathlib.Path(path)
    path.write_text(path.read_text().replace("status: To Do", "status: Done"))
    subprocess.run(["git", "commit", "-qam", name], check=True)
answer = {"status": "blocked" if step == "ask" else "unit_done", "unit": "x", "units_done": len(close), "waiting": [],
          "review": "not_asked", "note": "n"}
print(json.dumps({"structured_output": answer}))
"""
CHECK = f'"{sys.executable}" check.py'


class RunUnitsTest(unittest.TestCase):
    def setUp(self):
        git_maintenance.quiet(self)  # Git starts no background maintenance in the temporary repository.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.steps, self.fake, project = root / "steps", root / "fake.py", root / "project"
        fake = self.fake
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

    def test_a_group_needs_a_commit_for_each_unit(self):
        code, text, left = self.run_steps("group finished", "--by-group")
        self.assertEqual((code, left), (0, []))
        self.assertIn("Refused calls: 1 (WebFetch)", text)
        code, text, left = self.run_steps("overclaim done", "--by-group")
        self.assertEqual((code, left), (1, ["done"]))
        self.assertIn("2 unit(s) are done, but there are 1 new", text)

    def test_the_prompt_fits_the_kind_of_session(self):
        for more, there, missing in (((), "exactly one unit", "coordinator"), (("--by-group",), "coordinator", "exactly one unit")):
            text = self.run_steps("done", "--dry-run", *more)[1]
            self.assertIn(there, text)
            self.assertNotIn(missing, text)
            self.assertEqual("report file" in text, bool(more))  # Only a worker writes one.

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

    def test_dry_run_proves_the_check_and_starts_nothing(self):
        code, text, left = self.run_steps("done", "--dry-run")
        self.assertEqual((code, left), (0, ["done"]))
        self.assertIn("Read docs/runs/a/run-brief.md", text)
        self.assertIn("The check passes", text)
        for command, reason in (("exit 3", "The check does not pass"), ("echo x> report.txt", "The check changes files")):
            with self.subTest(command=command):
                code, text, left = self.run_steps("done", "--dry-run", "--check", command)
                self.assertEqual((code, left), (1, ["done"]))
                self.assertIn(reason, text)
        self.assertFalse(Path(".git/run_units").exists())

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


    def backlog(self, **tasks):
        """Write tasks as name=(dependencies, more lines) and commit them."""
        self.fake.write_text(FAKE_BACKLOG)
        folder = Path("backlog/tasks")
        folder.mkdir(parents=True)
        Path("backlog/config.yml").write_text('statuses: ["To Do", "In Progress", "Done"]\n')
        for name, (needs, more) in tasks.items():
            number = name[1:].replace("_", ".")
            listed = "".join(f"\n  - TASK-{need}" for need in needs) or " []"
            text = f"---\nid: TASK-{number}\ntitle: >-\n  Long\n  title\nstatus: To Do\ndependencies:{listed}\n{more}---\n"
            (folder / f"task-{number}.md").write_text(text)
        self.git("add", ".")
        self.git("commit", "-qm", "backlog")

    def asked(self):
        return Path("asked.txt").read_text().strip("|").split("|")

    def test_backlog_gives_the_order_and_the_end(self):
        self.backlog(t1=(["3"], ""), t2=([], "ordinal: 5\n"), t3=([], "ordinal: 1\n"))
        code, text, _ = self.run_steps("close close close", "--backlog", "backlog")
        self.assertEqual((code, self.asked()), (0, ["TASK-3", "TASK-2", "TASK-1"]), text)

    def test_a_task_that_waits_does_not_stop_the_others(self):
        self.backlog(t1=([], ""), t2=(["1"], ""), t3=([], ""))
        code, text, _ = self.run_steps("ask close", "--backlog", "backlog", "--units", "5")
        self.assertEqual((code, self.asked()), (3, ["TASK-1", "TASK-3"]), text)
        self.assertIn("TASK-1, TASK-2", text)

    def test_groups_follow_the_dependencies_and_go_on_after_a_part(self):
        self.backlog(t1=([], ""), t2=(["1"], ""), t3=(["2"], ""), t4=(["3"], ""))
        more = ("--backlog", "backlog", "--by-group", "--group-size", "3")
        code, text, _ = self.run_steps("close all", *more)
        self.assertEqual((code, self.asked()), (0, ["TASK-1 TASK-2 TASK-3", "TASK-2 TASK-3 TASK-4"]), text)

    def test_subtasks_and_milestones(self):
        self.backlog(
            t1=(["9"], "milestone: m-1\n"), t1_1=([], "parent_task_id: TASK-1\n"), t2=(["1"], "milestone: m-1\n"),
            t9=([], "milestone: m-0\n"), t8=([], "milestone: m-2\n"),
        )
        self.assertEqual(self.run_steps("close", "--backlog", "backlog", "--milestone", "m-1")[0], 3)
        self.assertEqual(self.run_steps("close", "--backlog", "backlog", "--milestone", "M-0")[0], 0)
        self.assertEqual(self.run_steps("close close", "--backlog", "backlog", "--milestone", "m-1")[0], 0)
        self.assertEqual(self.asked(), ["TASK-9", "TASK-1.1", "TASK-2"])
        self.assertEqual(self.run_steps("close", "--backlog", "backlog", "--milestone", "m-7")[0], 2)

    def test_does_not_trust_the_word_of_the_agent_about_a_task(self):
        self.backlog(t1=([], ""), t9=(["1"], ""))
        for step, reason in (("claim", 'not every task is "Done"'), ("other", "closed other tasks: TASK-9")):
            with self.subTest(step=step):
                code, text, _ = self.run_steps(step, "--backlog", "backlog")
                self.assertEqual(code, 1)
                self.assertIn(reason, text)

    def test_order_and_comparison_of_tasks(self):
        self.backlog(t1=([], ""), t2=([], "parent_task_id: TASK-5\n"), t3=(["4"], ""), t5=([], ""))
        task = Path("backlog/tasks/task-3.md")
        task.write_text(task.read_text().replace("To Do", "In Progress"))
        Path("backlog/completed").mkdir()
        Path("backlog/completed/task-4.md").write_text("---\nid: TASK-4\nstatus: To Do\n---\n")
        options = mock.Mock(backlog="backlog", milestone=None)
        before = run_units.Backlog("backlog")
        self.assertEqual(before.order(), ["TASK-3", "TASK-1", "TASK-2"])
        for number in (2, 5):  # The session may also close the frame of its last subtask.
            task = Path(f"backlog/tasks/task-{number}.md")
            task.write_text(task.read_text().replace("To Do", "Done"))
        names = ["TASK-1", "TASK-2", "TASK-3"]
        for waiting, left_out in (([], set()), (["TASK-1: Long title"], {"TASK-1"}), (["task-3", "TASK-1.2", "TASK-12"], {"TASK-3"})):
            answer = {"status": "unit_done", "units_done": 1, "waiting": waiting}
            self.assertEqual(run_units.compare(options, before, names, answer), left_out)

    def test_backlog_without_its_settings_does_not_start(self):
        self.backlog(t1=([], ""))
        self.git("rm", "-q", "backlog/config.yml")
        self.git("commit", "-qm", "no settings")
        code, text, _ = self.run_steps("close", "--backlog", "backlog")
        self.assertEqual(code, 2)
        self.assertIn("backlog/config.yml", text)

    def test_backlog_with_an_unknown_dependency_or_outside_git_does_not_start(self):
        self.backlog(t1=(["7"], ""))
        code, text, _ = self.run_steps("close", "--backlog", "backlog")
        self.assertEqual(code, 2)
        self.assertIn("TASK-7", text)
        self.assertEqual(self.run_steps("close", "--backlog", "elsewhere")[0], 2)


class CommandTest(unittest.TestCase):
    def test_reads_the_result_with_and_without_the_verbose_setting(self):
        result = {"is_error": False, "total_cost_usd": 1, "session_id": "s",
                  "structured_output": {"status": "blocked"}}
        for output in (result, [{"type": "system"}, result]):
            self.assertEqual(run_units.read_answer(0, json.dumps(output)), ({"status": "blocked"}, 1, "s", []))
        for output in ("", "[]", "no JSON"):
            with self.assertRaises(run_units.Stop):
                run_units.read_answer(0, output)

    def test_a_closed_terminal_does_not_lose_the_log(self):
        with tempfile.TemporaryDirectory() as folder:
            log, closed = Path(folder) / "a.log", mock.Mock()
            closed.write.side_effect = OSError
            run_units.say("Stopped.", log, closed)
            self.assertIn("Stopped.", log.read_text(encoding="utf-8"))

    def test_waits_at_a_usage_limit_only_when_asked(self):
        name = "CLAUDE_CODE_RETRY_WATCHDOG"
        with mock.patch.dict(os.environ):
            os.environ.pop(name, None)
            self.assertNotIn(name, run_units.session_environment(mock.Mock(wait_at_limit=False), 60))
            waiting = run_units.session_environment(mock.Mock(wait_at_limit=True), 60)
        self.assertEqual((waiting[name], waiting[name + "_MAX_USAGE_LIMIT_WAIT_MS"]), ("1", "60000"))

    def test_command_never_skips_permissions(self):
        options = mock.Mock(permission_mode="auto", turns=5, budget=1.0, model=None)
        with mock.patch.object(run_units.shutil, "which", return_value="claude"):
            command = run_units.session_command(options)
        self.assertEqual(json.loads(command[command.index("--json-schema") + 1]), run_units.ANSWER)
        self.assertEqual(command[command.index("--permission-prompts") + 1], "none")
        self.assertIn("Bash(git push *)", command)
        self.assertIn("PowerShell(git push *)", command)
        self.assertNotIn("bypass", " ".join(command))


if __name__ == "__main__":
    unittest.main()
