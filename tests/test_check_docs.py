import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import check_docs  # noqa: E402


class CheckDocsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def problems(self):
        return [problem for _, problem in check_docs.check(self.root)]

    def test_valid_links_and_anchors(self):
        self.write("a.md", "[b](b.md#who-starts-the-next-unit) [top](#title) [web](https://example.org)\n\n# Title\n")
        self.write("b.md", "## Who starts the next unit?\n")
        self.assertEqual(self.problems(), [])

    def test_broken_link_and_anchor(self):
        self.write("a.md", "[x](missing.md) [y](b.md#nothing)")
        self.write("b.md", "# Title\n")
        self.assertEqual(self.problems(), ["broken link: missing.md", "missing anchor: b.md#nothing"])

    def test_links_in_code_are_ignored(self):
        self.write("a.md", "`[x](missing.md)`\n\n```text\n[y](missing.md)\n```\n")
        self.assertEqual(self.problems(), [])

    def test_repeated_headings_get_numbers(self):
        self.assertEqual(check_docs.anchors("# One\n\n## One\n"), {"one", "one-1"})

    def test_link_outside_the_repository(self):
        self.write("a.md", "[x](..)")
        self.assertEqual(self.problems(), ["link leaves the repository: .."])

    def test_citations(self):
        self.write("docs/research/README.md", "[n](n.md)")
        self.write("docs/research/n.md", "Fact [S1][S3].\n\n## Sources\n\n| S1 | a |\n| S2 | b |\n")
        self.assertEqual(self.problems(), ["citation without a source: S3", "source never cited: S2"])

    def test_note_must_be_in_the_index(self):
        self.write("docs/research/README.md", "# Index\n")
        self.write("docs/research/n.md", "Fact [S1].\n\n## Sources\n\n| S1 | a |\n")
        self.assertEqual(self.problems(), ["page missing from the research index"])

    def test_method_page_must_be_in_the_index(self):
        self.write("docs/method/README.md", "[a](a.md#part) `[b](b.md)` [c](./c.md)\n")
        self.write("docs/method/a.md", "## Part\n")
        self.write("docs/method/c.md", "# C\n")
        self.write("docs/method/b.md", "# B\n")
        self.assertEqual(self.problems(), ["page missing from the method index"])

    def test_local_paths(self):
        self.write("a.md", "See C:" + "\\Users\\someone\\file")
        self.write("b.md", "See /home" + "/someone/file")
        self.write("c.md", "Read ~/.claude/settings.json")
        self.assertEqual(self.problems(), ["local user path", "local user path"])


if __name__ == "__main__":
    unittest.main()
