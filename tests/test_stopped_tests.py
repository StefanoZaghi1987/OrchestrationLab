import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / ".github" / "scripts"))
import stopped_tests  # noqa: E402

LINES = [f"line {number}" for number in range(1, 31)]


class StoppedTestsTest(unittest.TestCase):
    def shown(self, log_lines, roots=()):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "tests.log"
            log.write_bytes("\n".join(log_lines).encode())
            with contextlib.redirect_stdout(io.StringIO()) as out:
                stopped_tests.show(str(log), [str(Path(folder) / name) for name in roots])
        return out.getvalue().splitlines()

    def launcher(self, folder, lines):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "launcher.out").write_bytes("\n".join(lines).encode())

    def test_the_log_becomes_one_annotation_with_its_last_lines(self):
        (one,) = self.shown(LINES)
        self.assertTrue(one.startswith("::error title=tests.log::"))
        self.assertEqual(one.removeprefix("::error title=tests.log::"), "%0A".join(LINES[-25:]))

    def test_the_lines_of_windows_are_treated_as_line_ends(self):
        (one,) = self.shown(["line 1\r", "line 2\r"])
        self.assertTrue(one.endswith("line 2"))

    def test_each_launcher_output_becomes_one_annotation_with_its_last_lines(self):
        long_lines = [f"out {number}" for number in range(1, 21)]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "one").mkdir()
            (root / "two" / "deep").mkdir(parents=True)
            self.launcher(root / "one", long_lines)
            self.launcher(root / "two" / "deep", ["only one line"])
            (root / "other.out").write_bytes(b"not a launcher\n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                # The same root twice is one root, and a root inside another root says each file once.
                stopped_tests.show(str(root / "absent.log"), [str(root), str(root), str(root / "one")])
        one, two = out.getvalue().splitlines()
        self.assertTrue(one.startswith(f"::error title={root / 'one' / 'launcher.out'}::"))
        self.assertEqual(one.split("::", 2)[2], "%0A".join(long_lines[-15:]))
        self.assertEqual(two.split("::", 2)[2], "only one line")

    def test_ten_annotations_at_most_and_the_rest_is_cut_at_the_end(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for number in range(12):
                self.launcher(root / f"n{number:02d}", [f"out {number}"])
            (root / "tests.log").write_bytes(b"one line\n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                stopped_tests.show(str(root / "tests.log"), [str(root)])
        annotations = out.getvalue().splitlines()
        self.assertEqual(len(annotations), 10)
        self.assertEqual(annotations[0], "::error title=tests.log::one line")
        self.assertTrue(annotations[-1].startswith(f"::error title={root / 'n08' / 'launcher.out'}::"))
        self.assertNotIn(f"{root / 'n09' / 'launcher.out'}", out.getvalue())

    def test_a_line_without_an_end_of_file_is_still_a_line(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "tests.log"
            log.write_bytes(b"test_hang (tests.test_b.B.test_hang) ... ")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                stopped_tests.show(str(log), [])
        (one,) = out.getvalue().splitlines()
        self.assertTrue(one.endswith("test_hang (tests.test_b.B.test_hang) ... "))

    def test_lines_that_do_not_fit_are_dropped_from_the_front(self):
        kept = stopped_tests.fitted(["a" * 100] * 60)
        self.assertEqual(len(kept), 38)  # Thirty-eight lines of one hundred characters fit; thirty-nine do not.
        self.assertEqual(sum(len(line) + 3 for line in kept), 3914)

    def test_the_growing_of_a_percent_happens_before_the_fitting(self):
        kept = stopped_tests.fitted(["%" * 100] * 20)  # Each line grows to three hundred characters when it is escaped.
        self.assertEqual(len(kept), 13)

    def test_one_line_longer_than_an_annotation_keeps_its_end(self):
        (kept,) = stopped_tests.fitted(["head" + "x" * 5000 + "tail"])
        self.assertEqual(len(kept), stopped_tests.LONGEST)
        self.assertTrue(kept.endswith("tail"))

    def test_nothing_is_printed_without_a_log_and_without_a_launcher(self):
        self.assertEqual(self.shown([], ("absent",)), [])

    @unittest.skipIf(os.name == "nt", "a pipe with a name needs POSIX")
    def test_a_pipe_with_the_name_of_a_launcher_is_skipped(self):
        # A pipe that the step opens would block it for ever: collect keeps regular files only.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "pipe").mkdir()
            os.mkfifo(str(root / "pipe" / "launcher.out"))
            (root / "real").mkdir()
            (root / "real" / "launcher.out").write_bytes(b"one line\n")
            self.assertEqual(stopped_tests.collect([str(root)]), [str(root / "real" / "launcher.out")])
            with contextlib.redirect_stdout(io.StringIO()) as out:
                stopped_tests.show(str(root / "absent.log"), [str(root)])
        (one,) = out.getvalue().splitlines()
        self.assertTrue(one.endswith("one line"))

    def test_a_file_longer_than_the_tail_gives_no_half_line(self):
        # The read takes the last TAIL bytes, and its first line is dropped: no line is half reported.
        with tempfile.TemporaryDirectory() as folder:
            launcher = Path(folder) / "launcher.out"
            launcher.write_bytes(b"a" * (stopped_tests.TAIL * 2) + b"\ntail line\n")
            self.assertEqual(stopped_tests.lines_of(str(launcher), 15), ["tail line"])

    def test_a_total_that_lands_exactly_on_the_limit_is_kept(self):
        kept = stopped_tests.fitted(["b" * 3991, "end"])
        self.assertEqual(kept, ["b" * 3991, "end"])  # (3991 + 3) + (3 + 3): the last room of one annotation.

    def test_a_total_one_character_over_the_limit_drops_the_front_line(self):
        kept = stopped_tests.fitted(["b" * 3992, "end"])
        self.assertEqual(kept, ["end"])  # 4001: one over, and the line at the front is the one that leaves.

    def test_the_whole_line_of_an_annotation_stays_under_the_limit_of_github(self):
        # GitHub cuts a whole annotation at 4096 characters: title and message together.
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "tests.log"
            log.write_bytes(b"h" * 4200)  # One line with no end: only its last part fits an annotation.
            with contextlib.redirect_stdout(io.StringIO()) as out:
                stopped_tests.show(str(log), [])
        (line,) = out.getvalue().splitlines()
        self.assertEqual(len(line), len("::error title=tests.log::") + stopped_tests.LONGEST)
        self.assertLessEqual(len(line), 4096)


if __name__ == "__main__":
    unittest.main()
