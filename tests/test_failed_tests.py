import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / ".github" / "scripts"))
import failed_tests  # noqa: E402

RULE = "-" * 70
OUTPUT = f"""..F.E.
======================================================================
FAIL: test_one (tests.test_a.A.test_one)
{RULE}
Traceback (most recent call last):
  File "x.py", line 1, in test_one
AssertionError: 0 != 2

======================================================================
ERROR: test_two (tests.test_a.A.test_two)
{RULE}
Traceback (most recent call last):
  File "x.py", line 2, in test_two
OSError: [Errno 39] Directory not empty: '/tmp/a'

{RULE}
Ran 4 tests in 0.001s

FAILED (failures=1, errors=1)
"""


class FailedTestsTest(unittest.TestCase):
    def annotations(self, output):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            failed_tests.annotations(output)
        return out.getvalue().splitlines()

    def test_each_failure_and_error_becomes_one_annotation_with_its_traceback(self):
        one, two = self.annotations(OUTPUT)
        self.assertEqual(
            one,
            "::error title=unittest::FAIL: test_one (tests.test_a.A.test_one)%0A"
            "Traceback (most recent call last):%0A  File \"x.py\", line 1, in test_one%0AAssertionError: 0 != 2",
        )
        self.assertTrue(two.startswith("::error title=unittest::ERROR: test_two (tests.test_a.A.test_two)%0A"))
        self.assertTrue(two.endswith("Directory not empty: '/tmp/a'"))

    def test_nothing_is_printed_for_a_run_that_passes(self):
        self.assertEqual(self.annotations(OUTPUT.replace("FAIL: ", "PASSED: ").replace("ERROR: ", "PASSED: ")), [])

    def test_ten_annotations_at_most(self):
        self.assertEqual(len(self.annotations(f"ERROR: test_x\n{RULE}\nTraceback\n{RULE}\n" * 13)), 10)

    def test_a_percent_and_the_line_ends_of_windows(self):
        (line,) = self.annotations(f"ERROR: test_x\r\n{RULE}\r\nTraceback\r\n100% bad\r\n")
        self.assertEqual(line, "::error title=unittest::ERROR: test_x%0ATraceback%0A100%25 bad")


if __name__ == "__main__":
    unittest.main()
