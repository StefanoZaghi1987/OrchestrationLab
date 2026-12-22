"""Checks of the skill as it is installed: no model is called."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "plan-run"
sys.path.insert(0, str(ROOT / "tools"))
import build_skill  # noqa: E402
import check_docs  # noqa: E402

SCRIPTS = ("run_units.py", "context_alarm.py", "measure_runs.py")


class SkillTextTest(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_only_name_and_description(self):
        header = re.match(r"---\n(.*?)\n---\n", self.text, re.S).group(1)
        fields = dict(line.split(": ", 1) for line in header.splitlines())
        self.assertEqual(set(fields), {"name", "description"})
        self.assertEqual(fields["name"], SKILL.name)
        self.assertLessEqual(len(fields["description"]), 1024)
        self.assertNotIn(": ", fields["description"])  # It would need quotes in YAML.

    def test_length(self):
        self.assertLess(len(self.text.splitlines()), 200)

    def test_no_harness_is_named(self):
        pages = [path for path in (ROOT / "docs/harnesses").glob("*.md") if path.name != "README.md"]
        self.assertTrue(pages)
        for page in pages:
            title = re.search(r"^# (.+)$", page.read_text(encoding="utf-8"), re.M).group(1)
            self.assertNotIn(title.lower(), self.text.lower())

    def test_every_rule_is_there(self):
        rules = re.findall(r"^- \*\*([PD]\d)\.", self.text, re.M)
        self.assertEqual(rules, [f"P{n}" for n in range(1, 10)] + [f"D{n}" for n in range(1, 6)])

    def test_named_files_exist(self):
        for name in re.findall(r"`(references/[\w./-]+\.md)`", self.text):
            self.assertTrue((SKILL / name).is_file(), name)
        for name in re.findall(r"`([\w-]+\.md)`", self.text):
            if name != "debrief.md":  # The file that the debrief writes.
                self.assertTrue((SKILL / "references/method" / name).is_file(), name)


class SkillFolderTest(unittest.TestCase):
    def test_copies_are_new(self):
        self.assertEqual(
            build_skill.differences(ROOT), {}, "The copies are old. Run: python tools/build_skill.py"
        )

    def test_no_link_leaves_the_skill(self):
        for page in SKILL.rglob("*.md"):
            for target in check_docs.LINK.findall(check_docs.strip_code(page.read_text(encoding="utf-8"))):
                if re.match(r"[a-z][a-z0-9+.-]*:|#", target, re.I):
                    continue
                linked = (page.parent / unquote(target.partition("#")[0])).resolve()
                with self.subTest(page=page.name, target=target):
                    self.assertTrue(linked.is_file())
                    self.assertIn(SKILL, linked.parents)


class InstalledSkillTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / "sample project"
        self.skill = self.project / ".claude/skills/plan-run"
        shutil.copytree(SKILL, self.skill, ignore=shutil.ignore_patterns("__pycache__"))

    def start(self, *command, **options):
        return subprocess.run(
            command, cwd=self.project, capture_output=True, encoding="utf-8", timeout=60, **options
        )

    def test_scripts_answer_from_a_copy(self):
        for name in SCRIPTS:
            with self.subTest(script=name):
                result = self.start(sys.executable, f".claude/skills/plan-run/scripts/{name}", "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout)

    def test_dry_run_of_the_start_command(self):
        run = self.project / "docs/runs/reports"
        run.mkdir(parents=True)
        for name in ("run-brief.md", "state.md"):
            shutil.copy(self.skill / "references/templates" / name, run)
        programs = self.project.parent / "simulated harness"
        programs.mkdir()
        windows = os.name == "nt"
        harness = programs / ("claude.cmd" if windows else "claude")
        harness.write_text("@exit /b 9\n" if windows else "#!/bin/sh\nexit 9\n")
        harness.chmod(0o755)
        environment = dict(os.environ, PATH=str(programs) + os.pathsep + os.environ["PATH"])
        for part in ("AUTHOR", "COMMITTER"):
            environment[f"GIT_{part}_NAME"], environment[f"GIT_{part}_EMAIL"] = "t", "t@example.org"
        for arguments in (("init", "-q"), ("checkout", "-qb", "feat"), ("add", "."), ("commit", "-qm", "start")):
            self.assertEqual(self.start("git", *arguments, env=environment).returncode, 0)

        script = ".claude/skills/plan-run/scripts/run_units.py"
        result = self.start(
            sys.executable, script, "docs/runs/reports", "--check", "git --version", "--dry-run", env=environment
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("simulated harness", result.stdout)
        self.assertIn("Read docs/runs/reports/run-brief.md", result.stdout)
        self.assertEqual(self.start("git", "status", "--porcelain", env=environment).stdout, "")


if __name__ == "__main__":
    unittest.main()
