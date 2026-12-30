import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / ".github" / "scripts"))
import annotations  # noqa: E402


class AnnotationsTest(unittest.TestCase):
    def test_the_limits_are_the_ones_of_github(self):
        self.assertEqual(annotations.MOST, 10)  # GitHub keeps ten annotations of one kind for each step.
        self.assertEqual(annotations.LONGEST, 4000)  # GitHub cuts an annotation at 4096 characters.

    def test_a_percent_and_a_line_end_are_escaped(self):
        self.assertEqual(annotations.escaped("100% bad\ngood"), "100%25 bad%0Agood")

    def test_the_lines_of_one_annotation_are_joined_with_a_line_end(self):
        self.assertEqual(annotations.joined(["one", "two"]), "one%0Atwo")


if __name__ == "__main__":
    unittest.main()
