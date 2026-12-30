import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import measure_runs

SECRET = "private text of the conversation"


def answer(name, minute, output=10, model="model-a", read=100):
    usage = {
        "input_tokens": 1,
        "cache_creation_input_tokens": 20,
        "cache_read_input_tokens": read,
        "output_tokens": output,
    }
    message = {"id": name, "model": model, "usage": usage, "content": SECRET}
    return {"type": "assistant", "timestamp": f"2026-01-01T10:{minute:02}:00.000Z", "message": message}


class MeasureRunsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def write(self, name, *records):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = (record if isinstance(record, str) else json.dumps(record) for record in records)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def run_main(self, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = measure_runs.main([str(self.folder), *arguments])
        return code, out.getvalue(), err.getvalue()

    def test_one_answer_on_several_lines_counts_once_with_largest_output(self):
        self.write("s1.jsonl", answer("m1", 0, output=3), answer("m1", 0, output=50), answer("m1", 0, output=50))
        group = measure_runs.measure([self.folder])["groups"][0]
        self.assertEqual((group["calls"], group["output"], group["cache_read"]), (1, 50, 100))
        self.assertEqual(group["mean_context"], 121)

    def test_answer_repeated_in_another_file_counts_once(self):
        self.write("s1.jsonl", answer("m1", 0))
        self.write("s2.jsonl", answer("m1", 0), answer("m2", 1))
        self.assertEqual(sum(g["calls"] for g in measure_runs.measure([self.folder])["groups"]), 2)

    def test_folders_of_several_systems_are_added(self):
        self.write("windows/s1.jsonl", answer("m1", 0))
        self.write("wsl/s2.jsonl", answer("m1", 0), answer("m2", 1))
        result = measure_runs.measure([self.folder / "windows", self.folder / "wsl"])
        self.assertEqual((result["sessions"], result["groups"][0]["calls"]), (2, 2))

    def test_roles_and_models_are_separate(self):
        self.write("s1.jsonl", answer("m1", 0), answer("m2", 1, model="model-b"))
        self.write("s1/subagents/agent-x.jsonl", answer("m3", 1))
        result = measure_runs.measure([self.folder])
        self.assertEqual(
            [(g["role"], g["model"]) for g in result["groups"]],
            [("main", "model-a"), ("main", "model-b"), ("subagent", "model-a")],
        )
        self.assertEqual((result["sessions"], result["subagents"]), (1, 1))

    def test_active_time_leaves_out_long_pauses_and_counts_parallel_work_once(self):
        self.write("s1.jsonl", answer("m1", 0), answer("m2", 5), answer("m3", 40))
        self.write("s1/subagents/agent-x.jsonl", answer("m4", 0), answer("m5", 5))
        result = measure_runs.measure([self.folder])
        self.assertEqual((result["active_minutes"], result["agent_minutes"]), (5.0, 10.0))

    def test_period_and_session_filters(self):
        self.write("s1.jsonl", answer("m1", 0), answer("m2", 10))
        self.write("s2.jsonl", answer("m3", 5))
        code, out, _ = self.run_main("--json", "--session", "s1", "--until", "2026-01-01T10:10:00Z")
        self.assertEqual((code, json.loads(out)["groups"][0]["calls"]), (0, 1))

    def test_damaged_lines_synthetic_answers_and_compactions(self):
        compaction = {"type": "system", "subtype": "compact_boundary", "uuid": "u1", "timestamp": "2026-01-01T10:01:00Z"}
        self.write("s1.jsonl", answer("m1", 0), '{"type": "assis', answer("x", 1, model="<synthetic>"), compaction)
        result = measure_runs.measure([self.folder])
        self.assertEqual((result["damaged_lines"], result["compactions"], result["groups"][0]["calls"]), (1, 1, 1))

    def test_unknown_format_stops_without_showing_text(self):
        for field in ("id", "usage", "model"):
            with self.subTest(field=field):
                record = answer("m1", 0)
                del record["message"][field]
                self.write("s1.jsonl", record)
                code, out, err = self.run_main()
                self.assertEqual((code, out), (2, ""))
                self.assertIn(f"line 1: missing '{field}'", err)
                self.assertNotIn(SECRET, err)

    def test_missing_cache_counters_are_reported(self):
        short, full = answer("m1", 0), answer("m1", 0)
        for record in (short, other := answer("m2", 1)):
            del record["message"]["usage"]["cache_read_input_tokens"]
            del record["message"]["usage"]["cache_creation_input_tokens"]
        self.write("s1.jsonl", short, full, other)
        result = measure_runs.measure([self.folder])
        self.assertEqual((result["calls_without_cache_counters"], result["groups"][0]["cache_read"]), (1, 100))

    def test_output_contains_no_conversation_text(self):
        self.write("s1.jsonl", answer("m1", 0))
        for arguments in ((), ("--json",)):
            self.assertNotIn(SECRET, self.run_main(*arguments)[1])

    def test_many_files_give_the_same_result_in_parallel(self):
        for number in range(25):
            self.write(f"s{number:02}.jsonl", answer(f"m{number}", 0), answer("shared", 1))
        self.assertEqual(measure_runs.measure([self.folder])["groups"][0]["calls"], 26)

    def test_missing_folder_is_an_error(self):
        self.write("s1.jsonl", answer("m1", 0))
        with self.assertRaises(SystemExit) as stop:
            self.run_main(str(self.folder / "wrong"))
        self.assertEqual(stop.exception.code, 2)

    def test_empty_folder(self):
        self.assertEqual(self.run_main()[0], 1)


if __name__ == "__main__":
    unittest.main()
