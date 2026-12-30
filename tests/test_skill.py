"""Checks of the skill as it is installed: no model is called."""

import json
import os
import re
import shlex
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
sys.path.insert(0, str(ROOT / "tests"))
import git_maintenance  # noqa: E402
import build_skill  # noqa: E402
import check_docs  # noqa: E402

SCRIPTS = ("run_units.py", "run_isolated.py", "measure_runs.py")


class PackageTest(unittest.TestCase):
    def test_name_and_version_agree(self):
        plugin = json.loads((SKILL / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        (entry,) = market["plugins"]
        self.assertEqual(plugin["name"], SKILL.name)
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual((ROOT / entry["source"]).resolve(), SKILL)
        self.assertNotIn("version", entry)  # The number has one home: plugin.json.
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        newest = re.search(r"^## (\S+) - \d{4}-\d{2}-\d{2}$", changelog, re.M).group(1)
        self.assertEqual(newest, plugin["version"])

    def test_the_hooks_and_the_option_are_declared(self):
        hooks = json.loads((SKILL / "hooks/hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(hooks["modules"], ["./context-alarm.mjs"])
        plugin = json.loads((SKILL / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        option = plugin["userConfig"]["compaction_defence"]
        self.assertEqual(option["type"], "boolean")
        self.assertIs(option["default"], True)
        for part in ("title", "description"):
            self.assertTrue(option[part].strip(), part)
        self.assertEqual(plugin["engines"], {"claude-code": ">=2.1.333"})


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
        # Each rule stands at its step, so the order is free.
        self.assertEqual(sorted(rules), [f"D{n}" for n in range(1, 6)] + [f"P{n}" for n in range(1, 10)])

    def test_named_files_exist(self):
        for name in re.findall(r"`(references/[\w./-]+\.md)`", self.text):
            self.assertTrue((SKILL / name).is_file(), name)
        for name in re.findall(r"`([\w-]+\.md)`", self.text):
            if name != "debrief.md":  # The file that the debrief writes.
                self.assertTrue((SKILL / "references/method" / name).is_file(), name)


    def test_named_sections_exist(self):
        headings = "\n".join(
            re.sub(r"^#+ ", "# ", line)
            for page in (SKILL / "references").rglob("*.md")
            for line in page.read_text(encoding="utf-8").splitlines()
            if line.startswith("#")
        ).splitlines()
        named = re.findall(r'(?:section|from) "([^"]+)"', self.text)
        self.assertGreaterEqual(len(named), 6)
        for name in named:
            self.assertIn(f"# {name}", headings)


class RunBriefTest(unittest.TestCase):
    """The session that builds does not load the skill: the run brief must hold what it needs."""

    def test_the_builder_gets_the_rules(self):
        text = (SKILL / "references/templates/run-brief.md").read_text(encoding="utf-8")
        for part in ("**Start:**", "Final review:", "**Test first:**", "**Review of a unit,**", "unit-brief.md"):
            self.assertIn(part, text)
        # The debrief starts the final review. As a review of a unit, it would block the unit.
        self.assertIn("| <script only or independent> |", text)


class DebriefTest(unittest.TestCase):
    def test_the_next_preflight_gets_its_measures(self):
        text = (SKILL / "references/templates/debrief.md").read_text(encoding="utf-8")
        for part in ("Longest unit:", "Largest context:"):
            self.assertIn(part, text)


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
        git_maintenance.quiet(self)  # Before the environment is copied: the git of the run inherits it.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / "sample project"
        self.skill = self.project / ".claude/skills/plan-run"
        shutil.copytree(SKILL, self.skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.environment = dict(os.environ)
        for part in ("AUTHOR", "COMMITTER"):
            self.environment[f"GIT_{part}_NAME"], self.environment[f"GIT_{part}_EMAIL"] = "t", "t@example.org"

    def start(self, *command, **options):
        return subprocess.run(
            command, cwd=self.project, capture_output=True, encoding="utf-8", timeout=60,
            **{"env": self.environment, **options},
        )

    def git(self, *arguments):
        result = self.start("git", *arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_scripts_answer_from_a_copy(self):
        for name in SCRIPTS:
            with self.subTest(script=name):
                result = self.start(sys.executable, f".claude/skills/plan-run/scripts/{name}", "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout)

    def test_the_search_finds_runs_on_local_and_remote_branches(self):
        text = (self.skill / "SKILL.md").read_text(encoding="utf-8")
        search = shlex.split(re.search(r"^git log .+$", text, re.M).group())[1:]
        self.git("init", "-q", "--bare", "../origin.git")
        self.git("init", "-q")
        self.git("checkout", "-qb", "trunk")
        self.git("commit", "-qm", "start", "--allow-empty")
        self.git("remote", "add", "origin", "../origin.git")
        for name in ("local", "remote"):
            state = self.project / f"docs/runs/{name}/state.md"
            state.parent.mkdir(parents=True)
            state.write_text("open")
            (state.parent / "run-brief.md").write_text("brief")
            self.git("checkout", "-qb", name, "trunk")
            self.git("add", "docs")
            self.git("commit", "-qm", name)
        self.git("push", "-q", "origin", "remote")
        self.git("checkout", "-q", "trunk")
        self.git("branch", "-qD", "remote")
        found = self.git(*search)
        self.assertIn("A\tdocs/runs/local/state.md", found)
        self.assertIn("A\tdocs/runs/remote/state.md", found)
        self.assertNotIn("run-brief.md", found)  # Only state files: the output grows with each run.
        # A deleted run is not open, also if another run starts in the same commit with the same text.
        self.git("checkout", "-q", "local")
        self.git("mv", "docs/runs/local", "docs/runs/next")
        self.git("commit", "-qm", "next")
        newest = self.git(*search)
        # Git shows this as a rename. The option --no-renames is no way out: Claude Code then asks for approval.
        self.assertNotIn("--no-renames", search)
        renamed = "R100\tdocs/runs/local/state.md\tdocs/runs/next/state.md"
        self.assertLess(newest.index(renamed), newest.index("A\tdocs/runs/local/state.md"))

    def test_dry_run_of_the_start_command(self):
        outside = self.project.parent / "personal skills" / "plan-run"
        shutil.copytree(self.skill, outside)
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
        environment = dict(self.environment, PATH=str(programs) + os.pathsep + os.environ["PATH"])
        for arguments in (("init", "-q"), ("checkout", "-qb", "feat"), ("add", "."), ("commit", "-qm", "start")):
            self.assertEqual(self.start("git", *arguments, env=environment).returncode, 0)

        # The skill is installed in the project, or somewhere else, such as a personal folder.
        for script in (".claude/skills/plan-run/scripts/run_units.py", str(outside / "scripts/run_units.py")):
            with self.subTest(script=script):
                result = self.start(
                    sys.executable, script, "docs/runs/reports", "--check", "git --version", "--dry-run", env=environment
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("simulated harness", result.stdout)
                self.assertIn("Read docs/runs/reports/run-brief.md", result.stdout)
                self.assertIn("The check passes", result.stdout)
        self.assertEqual(self.start("git", "status", "--porcelain", env=environment).stdout, "")


if __name__ == "__main__":
    unittest.main()
