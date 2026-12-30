import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build_skill  # noqa: E402

PUBLIC = build_skill.PUBLIC


class BuildSkillTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.skill = self.root / "skills/plan-run"
        for name in build_skill.EXACT:
            self.write(name, f"content of {name} [x](missing.md)\n")
        self.write("docs/method/a.md", "# A\n")
        self.write("docs/harnesses/h.md", "# H\n")
        self.write("templates/t.md", "# T\n")
        self.write("templates/agent-rule.md", "Read `<path to OrchestrationLab>/docs/method/a.md`.\n")
        self.write("docs/research/note.md", "# Note\n")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def page(self, text):
        """Return the copy of a method page that has this text."""
        self.write("docs/method/page.md", text)
        return build_skill.render(self.root)["references/method/page.md"]

    def run_main(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = build_skill.main(list(arguments), self.root)
        return code, output.getvalue()

    def snapshot(self):
        return {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in self.skill.rglob("*") if path.is_file()}

    def test_files_of_the_skill(self):
        self.assertEqual(
            set(build_skill.render(self.root)),
            {
                "references/method/a.md",
                "references/harnesses/h.md",
                "references/templates/t.md",
                "scripts/run_units.py",
                "scripts/run_isolated.py",
                "scripts/engines.py",
                "scripts/engine_docker.py",
                "scripts/container/Dockerfile",
                "scripts/container/entrypoint.sh",
                "scripts/measure_runs.py",
                "LICENSE",
            },
        )

    def test_scripts_and_licence_are_not_changed(self):
        files = build_skill.render(self.root)
        self.assertEqual(files["LICENSE"], "content of LICENSE [x](missing.md)\n")
        self.assertEqual(files["scripts/run_units.py"], "content of tools/run_units.py [x](missing.md)\n")

    def test_link_to_a_copied_file(self):
        self.assertEqual(
            self.page("[t](../../templates/t.md) [t](../../templates/t.md#part) [a](a.md#a) [s](../../tools/run_units.py)"),
            "[t](../templates/t.md) [t](../templates/t.md#part) [a](a.md#a) [s](../../scripts/run_units.py)",
        )

    def test_link_to_another_file(self):
        self.assertEqual(
            self.page("[n](../research/note.md) [`n`](../research/note.md#facts) [r](../../templates/agent-rule.md)"),
            f"[n]({PUBLIC}docs/research/note.md) [`n`]({PUBLIC}docs/research/note.md#facts)"
            f" [r]({PUBLIC}templates/agent-rule.md)",
        )

    def test_external_links_and_anchors_stay(self):
        text = "[w](https://example.org/a.md#b) [W](HTTPS://example.org/a.md) [m](mailto:a@example.org) [p](#part)\n"
        self.assertEqual(self.page(text), text)

    def test_links_in_code_stay(self):
        text = "`[x](missing.md)`\n\n```text\n[y](../research/note.md)\n```\n"
        self.assertEqual(self.page(text), text)
        after = self.page(text + "[n](../research/note.md)\n")
        self.assertEqual(after, text + f"[n]({PUBLIC}docs/research/note.md)\n")

    def test_command_path(self):
        self.assertEqual(
            self.page('```shell\npython "<path to OrchestrationLab>/tools/run_units.py"\n```\n'),
            '```shell\npython "<path to this skill>/scripts/run_units.py"\n```\n',
        )

    def test_other_use_of_the_placeholder_stops_the_build(self):
        with self.assertRaisesRegex(build_skill.BuildError, "docs/method/page.md"):
            self.page("`<path to OrchestrationLab>/docs/vision.md`")

    def test_missing_target_stops_the_build(self):
        self.write("docs/method/page.md", "[x](missing.md#part)")
        code, output = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("docs/method/page.md: broken link: missing.md#part", output)
        self.assertFalse(self.skill.exists())

    def test_check_reports_and_writes_nothing(self):
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(self.run_main("--check")[0], 0)
        self.write("skills/plan-run/SKILL.md", "by hand")
        self.write("skills/plan-run/references/method/a.md", "changed")
        (self.skill / "LICENSE").unlink()
        self.write("skills/plan-run/references/templates/old.md", "old")
        self.write("skills/plan-run/scripts/old.py", "old")
        before = self.snapshot()
        code, output = self.run_main("--check")
        self.assertEqual(code, 1)
        for line in (
            "references/method/a.md: changed",
            "LICENSE: missing",
            "references/templates/old.md: no source",
            "scripts/old.py: no source",
            "Run: python tools/build_skill.py",
        ):
            self.assertIn(line, output)
        self.assertNotIn("SKILL.md", output)
        self.assertEqual(self.snapshot(), before)

        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(self.run_main("--check")[0], 0)
        self.assertFalse((self.skill / "scripts/old.py").exists())
        self.assertEqual((self.skill / "SKILL.md").read_text(), "by hand")

    def test_second_build_changes_nothing(self):
        self.run_main()
        before = self.snapshot()
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(self.snapshot(), before)

    def test_windows_line_ends_are_not_a_difference(self):
        self.run_main()
        page = self.skill / "references/method/a.md"
        page.write_bytes(page.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.run_main("--check")[0], 0)


if __name__ == "__main__":
    unittest.main()
