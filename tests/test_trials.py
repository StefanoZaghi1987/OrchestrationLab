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

CASES = sorted(path.name for path in kit.CASES.iterdir())
ALL_RULES = {f"P{n}" for n in range(1, 10)} | {f"D{n}" for n in range(1, 6)}


def rules(text):
    return set(re.findall(r"\b[PD]\d\b", text))


class CasesTest(unittest.TestCase):
    def test_one_case_for_each_row_of_the_specification(self):
        text = (ROOT / "docs/specs/plan-run.md").read_text(encoding="utf-8")
        table = text.partition("| Case | Expected |\n|---|---|\n")[2].partition("\n\n")[0]
        self.assertEqual(len(CASES), len(table.splitlines()))

    def test_parts_of_a_case(self):
        for case in CASES:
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
        with mock.patch.dict(os.environ, {"CLAUDECODE": "1", "ANTHROPIC_MODEL": "x", "KEPT": "1"}):
            environment = kit.environment()
        self.assertNotIn("CLAUDECODE", environment)
        self.assertNotIn("ANTHROPIC_MODEL", environment)
        self.assertEqual((environment["KEPT"], environment["CLAUDE_CODE_DISABLE_AUTO_MEMORY"]), ("1", "1"))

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
