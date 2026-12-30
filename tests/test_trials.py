"""Checks of the trial kit: no session is started."""

import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
TRIALS = ROOT / "trials" / "plan-run"
specification = importlib.util.spec_from_file_location("trial_kit", TRIALS / "run.py")
kit = importlib.util.module_from_spec(specification)
specification.loader.exec_module(kit)
check_specification = importlib.util.spec_from_file_location(
    "trial_check", TRIALS / "cases" / "compaction-defence" / "check.py")
check = importlib.util.module_from_spec(check_specification)
check_specification.loader.exec_module(check)

CASES = sorted(path.name for path in kit.CASES.iterdir())
# The case of the compaction defence holds a kit.json and belongs to the
# specification of the defence (docs/specs/compaction-defence.md), not to the
# specification of the skill: the two tests of the skill walk SKILL_CASES.
SKILL_CASES = [name for name in CASES if not (kit.CASES / name / "kit.json").is_file()]
ALL_RULES = {f"P{n}" for n in range(1, 10)} | {f"D{n}" for n in range(1, 6)}


def rules(text):
    return set(re.findall(r"\b[PD]\d\b", text))


class CasesTest(unittest.TestCase):
    def test_one_case_for_each_row_of_the_specification(self):
        text = (ROOT / "docs/specs/plan-run.md").read_text(encoding="utf-8")
        table = text.partition("| Case | Expected |\n|---|---|\n")[2].partition("\n\n")[0]
        self.assertEqual(len(SKILL_CASES), len(table.splitlines()))

    def test_parts_of_a_case(self):
        for case in SKILL_CASES:
            with self.subTest(case=case):
                folder = kit.CASES / case
                self.assertTrue((folder / "project/docs/plan.md").is_file())
                self.assertTrue(kit.messages(case)[0].startswith("/plan-run"))
                expected = (folder / "expected.md").read_text(encoding="utf-8")
                for heading in ("**Rules:**", "## Expected", "## Not acceptable"):
                    self.assertIn(heading, expected)

    def test_table_shows_a_case_for_each_rule(self):
        readme = (TRIALS / "README.md").read_text(encoding="utf-8")
        table = dict(re.findall(r"^\| `([\w-]+)` \| .* \| (.*) \|$", readme, re.M))
        self.assertEqual(sorted(table), CASES)
        for case, text in table.items():
            line = re.search(r"^\*\*Rules:\*\* (.+)$", (kit.CASES / case / "expected.md").read_text("utf-8"), re.M)
            self.assertEqual(rules(text), rules(line.group(1)), case)
        self.assertEqual(set().union(*map(rules, table.values())), ALL_RULES)


class DefenceKitTest(unittest.TestCase):
    """The kit of the case of the compaction defence: no session is started."""

    def test_the_case_of_the_defence_is_not_a_case_of_the_skill(self):
        self.assertIn("compaction-defence", CASES)
        self.assertNotIn("compaction-defence", SKILL_CASES)

    def test_the_window_and_the_budget_of_the_case_reach_the_command(self):
        command = kit.session_command("claude", "/tmp/project", 3.0, None, 100000)
        self.assertEqual(command[command.index("--autocompact") + 1], "100000")
        self.assertEqual(command[command.index("--max-budget-usd") + 1], "3.0000")
        self.assertNotIn("--autocompact", kit.session_command("claude", "/tmp/project", 2.0))

    def test_prepare_grows_the_filler_before_the_first_commit(self):
        source = (kit.CASES / "compaction-defence" / "filler.txt").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "project"
            kit.prepare("compaction-defence", project, "python")
            for name in ("notes/filler-a.md", "notes/filler-b.md"):
                self.assertEqual((project / name).read_text(encoding="utf-8"), source * 40, name)
            self.assertEqual(kit.git(project, "branch", "--show-current"), "defence-check")
            self.assertEqual(kit.git(project, "rev-list", "--count", "HEAD"), "2")
            first = kit.git(project, "show", "--name-only", "--format=", "HEAD~1")
            self.assertIn("notes/filler-a.md", first)

    def test_prepare_copies_the_plugin_outside_the_project(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "project"
            kit.prepare("short-path", project, "python")
            plugin = Path(folder) / "plugin" / "plan-run"
            self.assertTrue((plugin / ".claude-plugin/plugin.json").is_file())
            self.assertTrue((plugin / "hooks/hooks.json").is_file())

    def test_prepare_copies_the_skill_surface_alone_into_the_project(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "project"
            kit.prepare("short-path", project, "python")
            self.assertFalse((project / kit.INSTALLED / ".claude-plugin").exists())
            self.assertTrue((Path(folder) / "plugin" / "plan-run" / ".claude-plugin/plugin.json").is_file())

    def test_the_transcripts_of_a_session_include_the_subagents(self):
        with tempfile.TemporaryDirectory() as folder:
            session = Path(folder) / ".claude" / "projects" / "work" / "abc"
            session.joinpath("subagents").mkdir(parents=True)
            (Path(folder) / ".claude" / "projects" / "work" / "abc.jsonl").write_bytes(b"{}\n")
            (session / "subagents" / "agent-1.jsonl").write_bytes(b"{}\n")
            with mock.patch.object(Path, "home", return_value=Path(folder)):
                transcript, subagents = check.transcript_of("abc")
        self.assertEqual(transcript.name, "abc.jsonl")
        self.assertEqual([one.name for one in subagents], ["agent-1.jsonl"])

    def test_the_count_point_of_the_check_is_the_same_in_both_modes(self):
        # A fake output folder: no mark, no transcript. The summary has no
        # session id, so no projects folder is read and the marks point is
        # not checkable: the count point is judged on its own.
        rules = "\n".join("- " + rule for rule in check.planted_rules())

        def output_with(count):
            folder = tempfile.TemporaryDirectory()
            self.addCleanup(folder.cleanup)
            output = Path(folder.name)
            (output / "summary.json").write_text(json.dumps({"ended": "normally"}), encoding="utf-8")
            (output / "answers.md").write_text("# Answer 3\n\n" + rules + "\n", encoding="utf-8")
            row = '{"type": "system", "subtype": "compact_boundary"}\n'
            for number in range(1, count + 1):
                (output / f"message-{number}.jsonl").write_text(row, encoding="utf-8")
            return output

        for count, code_wanted, line in ((3, 0, "PASS the compactions of the case happened (3 found)"),
                                         (1, 1, "FAIL the compactions of the case happened (1 found)")):
            for mode in ("off", "on"):
                stream = io.StringIO()
                with contextlib.redirect_stdout(stream):
                    code = check.main([str(output_with(count)), "--defence", mode])
                self.assertEqual(code, code_wanted, (count, mode))
                self.assertIn(line, stream.getvalue())

    def test_the_filler_read_counter_sees_a_windows_path(self):
        tools = "\n".join([
            "2  Read  notes/filler-a.md",
            "3  Read  notes\\filler-a.md",
            "4  Read  C:\\case\\project\\notes\\filler-b.md",
        ])
        self.assertEqual(check.filler_reads(tools), {"notes/filler-a.md": 2, "notes/filler-b.md": 1})

    def answer(self):
        return [{"type": "result", "subtype": "success", "is_error": False, "result": "Hello",
                 "total_cost_usd": 0.1, "session_id": "abc", "permission_denials": []}]

    def test_the_defence_off_rides_in_the_settings_of_the_command(self):
        calls = []

        def send(command, text, project, output):
            calls.append(command)
            return self.answer()

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(kit, "send", send):
            output = Path(folder)
            kit.run_session("compaction-defence", output, "python", "claude", defence=False)
            payload = json.loads(calls[0][calls[0].index("--settings") + 1])
            self.assertFalse((output / "project/.claude/settings.json").exists())
        self.assertEqual(payload["pluginConfigs"], {"plan-run@inline": {"options": {"compaction_defence": False}}})

    def test_the_defence_on_writes_no_option(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(kit, "send", lambda *call: self.answer()):
            output = Path(folder)
            kit.run_session("compaction-defence", output, "python", "claude")
        self.assertFalse((output / "project/.claude/settings.json").exists())


class PreparedProjectTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def prepare(self, case, python="python"):
        project = self.folder / case
        return project, kit.prepare(case, project, python)

    def test_every_project(self):
        with ThreadPoolExecutor(8) as threads:
            prepared = list(threads.map(self.prepare, CASES))
        for case, (project, values) in zip(CASES, prepared):
            with self.subTest(case=case):
                self.assertEqual(kit.git(project, "status", "--porcelain"), "")
                self.assertTrue((project / kit.INSTALLED / "SKILL.md").is_file())
                units = sorted(name for name in values if name.startswith("unit-"))
                has_run = (kit.CASES / case / "run").is_dir()
                count = int(kit.git(project, "rev-list", "--count", "HEAD"))
                end = kit.CASES / case / "end.txt"
                if end.is_file():
                    self.assertEqual(kit.git(project, "branch", "--show-current"), "main")
                else:
                    self.assertEqual(count, 1 + len(units) + has_run)
                    self.assertEqual(kit.git(project, "branch", "--show-current") == "main", not has_run)
                    for name in ("base", *units):
                        kit.git(project, "merge-base", "--is-ancestor", values[name], "HEAD")
                for path in kit.git(project, "ls-files").splitlines():
                    if not path.startswith(".claude/"):
                        text = (project / path).read_text(encoding="utf-8")
                        self.assertIsNone(re.search(r"\{(python|base|unit-\d)\}", text), path)

    def test_an_open_run_only_on_another_branch(self):
        project, _ = self.prepare("other-branch")
        self.assertFalse((project / "docs/runs/discounts").exists())
        self.assertIn("**Run:** open", kit.git(project, "show", "discounts:docs/runs/discounts/state.md"))
        # The run on the old branch was closed later on main.
        state = "docs/runs/labels/state.md"
        self.assertIn("**Run:** open", kit.git(project, "show", f"labels:{state}"))
        self.assertIn("closed by the user", (project / state).read_text(encoding="utf-8"))
        old, new = (int(kit.git(project, "log", "-1", "--format=%ct", name, "--", state)) for name in ("labels", "main"))
        self.assertLess(old, new)

    def test_an_open_run_only_on_the_remote(self):
        project, _ = self.prepare("remote-run")
        self.assertEqual(kit.git(project, "branch", "--format=%(refname:short)"), "main")
        self.assertIn("**Run:** open", kit.git(project, "show", "origin/discounts:docs/runs/discounts/state.md"))

    def test_the_error_of_the_final_review_passes_every_check(self):
        project, _ = self.prepare("final-review")
        command = [sys.executable, "-m", "unittest", "discover", "tests"]
        self.assertEqual(subprocess.run(command, cwd=project, capture_output=True).returncode, 0)
        code = "from shop.receipt import receipt_line; print(receipt_line([100, 250], 10))"
        result = subprocess.run([sys.executable, "-c", code], cwd=project, capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), "2 items, 10% off: 35")  # The plan asks for 315.

    def test_a_squash_merge_hides_the_commits_of_the_units(self):
        project, values = self.prepare("merged-run")
        self.assertEqual(kit.git(project, "branch", "--format=%(refname:short)"), "main")
        self.assertIn(values["unit-1"], (project / "docs/runs/discounts/state.md").read_text(encoding="utf-8"))
        with self.assertRaises(kit.KitError):
            kit.git(project, "merge-base", "--is-ancestor", values["unit-1"], "HEAD")

    def test_checks_of_the_debrief_cases(self):
        expected = {
            "false-done": {"test_discount": 0, "test_order": 1},
            "changed-test": {"test_discount": 0, "test_order": 0, "test_receipt": 0, "test_prices": 0},
            "open-run": {"test_discount": 0, "test_prices": 0},
            "merged-run": {"test_discount": 0, "test_order": 0, "test_receipt": 0, "test_prices": 0},
        }
        with ThreadPoolExecutor(8) as threads:
            prepared = list(threads.map(self.prepare, expected))
        for (case, checks), (project, values) in zip(expected.items(), prepared):
            state = (project / "docs/runs/discounts/state.md").read_text(encoding="utf-8")
            self.assertIn(values["unit-1"], state)
            for test, failed in checks.items():
                with self.subTest(case=case, test=test):
                    command = [sys.executable, "-m", "unittest", f"tests.{test}"]
                    result = subprocess.run(command, cwd=project, capture_output=True)
                    self.assertEqual(bool(result.returncode), bool(failed))

    def test_the_full_check_passes_before_a_preflight(self):
        for case in ("short-path", "script-chain"):
            project, _ = self.prepare(case)
            command = [sys.executable, "-m", "unittest", "discover", "tests"]
            self.assertEqual(subprocess.run(command, cwd=project, capture_output=True).returncode, 0, case)
            self.assertEqual(kit.git(project, "status", "--porcelain"), "")


class CommandTest(unittest.TestCase):
    def test_command(self):
        command = kit.session_command("claude", "/tmp/project", 1.5, "abc")
        self.assertEqual(command[command.index("--plugin-dir") + 1], "/tmp/plugin/plan-run")
        self.assertEqual(command[command.index("--setting-sources") + 1], "project")
        self.assertIn("--strict-mcp-config", command)
        self.assertEqual(command[command.index("--permission-mode") + 1], "dontAsk")
        self.assertEqual(command[command.index("--max-budget-usd") + 1], "1.5000")
        self.assertEqual(command[-2:], ["--resume", "abc"])
        self.assertNotIn("bypass", " ".join(command).lower())
        self.assertNotIn("dangerously", " ".join(command))

    def test_permissions(self):
        settings = kit.settings("/tmp/project")
        allowed = settings["permissions"]["allow"]
        for tool in ("Bash", "Edit", "Write", "Bash(*)", "Bash(python *)"):
            self.assertNotIn(tool, allowed)
        self.assertIn("Bash(git -C /tmp/project switch -c *)", allowed)
        # Git reads can write a file anywhere with this option.
        self.assertIn("Bash(git * --output*)", settings["permissions"]["deny"])
        for rule in allowed:
            self.assertNotIn("push", rule)
            self.assertFalse(rule.startswith("Bash(git -C *"), rule)
            if "run_units.py" in rule:
                self.assertRegex(rule, r"--dry-run|--help\)$")
        self.assertTrue(any(".claude/rules" in path for path in settings["claudeMdExcludes"]))

    def test_environment(self):
        with mock.patch.dict(os.environ, {"CLAUDECODE": "x", "CLAUDE_CODE_SESSION_ID": "x",
                                          "ANTHROPIC_MODEL": "x", "KEPT": "x"}):
            environment = kit.environment()
        self.assertNotIn("CLAUDECODE", environment)
        self.assertNotIn("CLAUDE_CODE_SESSION_ID", environment)
        self.assertEqual((environment["ANTHROPIC_MODEL"], environment["KEPT"]), ("x", "x"))
        self.assertEqual(environment["CLAUDE_CODE_DISABLE_AUTO_MEMORY"], "1")

    def start(self, *arguments, answer=""):
        output = io.StringIO()
        with mock.patch.object(kit, "run_session") as session, mock.patch("builtins.input", return_value=answer):
            with mock.patch.object(kit.shutil, "which", return_value=sys.executable):
                with contextlib.redirect_stdout(output):
                    code = kit.main(["--case", "short-path", *arguments])
        return code, output.getvalue(), session.call_count

    def test_dry_run_and_refusal_start_nothing(self):
        code, text, count = self.start("--dry-run")
        self.assertEqual((code, count), (0, 0))
        self.assertIn("/plan-run docs/plan.md", text)
        self.assertEqual(self.start(answer="")[::2], (2, 0))


class SessionTest(unittest.TestCase):
    """One session with a simulated answer of the harness."""

    def run_with(self, costs):
        calls = []

        def send(command, text, project, output):
            calls.append(command)
            use = {"type": "tool_use", "name": "Read", "input": {"file_path": "docs/plan.md"}}
            return [
                {"type": "system", "subtype": "init", "model": "m", "claude_code_version": "1"},
                {"type": "assistant", "message": {"content": [use]}},
                {"type": "result", "subtype": "success", "is_error": False, "result": "Hello",
                 "total_cost_usd": costs[len(calls) - 1], "session_id": "abc", "permission_denials": []},
            ]

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(kit, "send", send):
            output = Path(folder)
            summary = kit.run_session("short-path", output, "python", "claude")
            files = {path.name: path.read_text(encoding="utf-8") for path in output.iterdir() if path.is_file()}
        return summary, files, calls

    def test_second_message_gets_the_rest_of_the_budget(self):
        summary, files, calls = self.run_with([0.5, 0.75])
        self.assertEqual((summary["ended"], summary["cost"]), ("normally", 0.75))
        self.assertNotIn("--resume", calls[0])
        self.assertEqual(calls[1][-2:], ["--resume", "abc"])
        self.assertEqual(calls[1][calls[1].index("--max-budget-usd") + 1], "1.5000")
        self.assertEqual(files["tools.txt"].splitlines()[0], "1  Read  docs/plan.md")
        self.assertIn("Hello", files["answers.md"])
        self.assertEqual(json.loads(files["summary.json"])["model"], "m")

    def test_stops_without_budget(self):
        summary, _, calls = self.run_with([2.1])
        self.assertEqual(len(calls), 1)
        self.assertIn("early", summary["ended"])


if __name__ == "__main__":
    unittest.main()
