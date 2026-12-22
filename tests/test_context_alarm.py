import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOL = Path(__file__).resolve().parent.parent / "tools" / "context_alarm.py"
sys.path.insert(0, str(TOOL.parent))
import context_alarm


class ContextAlarmTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = mock.patch.object(context_alarm, "FOLDER", Path(temporary.name) / "sizes")
        folder.start()
        self.addCleanup(folder.stop)

    def size(self, tokens, session="s-1"):
        return context_alarm.status({"session_id": session, "context_window": {"total_input_tokens": tokens}})

    def hook(self, session="s-1", **more):
        return context_alarm.hook({"session_id": session, "hook_event_name": "PostToolBatch", **more}, 1000)

    def test_warns_once_when_the_limit_is_passed(self):
        self.size(999)
        self.assertIsNone(self.hook())
        self.size(1000)
        answer = self.hook()["hookSpecificOutput"]
        self.assertEqual(answer["hookEventName"], "PostToolBatch")
        self.assertIn("1,000 tokens", answer["additionalContext"])
        self.assertIsNone(self.hook())

    def test_warns_again_after_a_compaction(self):
        for tokens, warns in ((2000, True), (100, False), (2000, True)):
            self.size(tokens)
            self.assertEqual(self.hook() is not None, warns)

    def test_sessions_are_separate_and_subagents_are_ignored(self):
        self.size(2000)
        self.assertIsNone(self.hook(session="s-2"))
        self.assertIsNone(self.hook(agent_id="a"))
        self.assertIsNotNone(self.hook())

    def test_missing_values_and_unsafe_names(self):
        self.assertEqual(context_alarm.status({"session_id": "s-1", "context_window": None}), "context 0k")
        self.size(2000, session="../s")
        self.assertFalse((context_alarm.FOLDER.parent / "s").exists())
        self.assertIsNone(self.hook(session="../s"))

    def test_a_size_that_cannot_be_saved_does_not_stop_the_status_line(self):
        context_alarm.FOLDER.write_text("a file, not a folder")
        self.assertEqual(self.size(2000), "context size not saved")

    def test_keeps_the_status_line_of_the_user(self):
        other = [sys.executable, "-c", "import sys, json; print(json.load(sys.stdin)['name'])"]
        data = json.dumps({"name": "mine"}).encode()
        done = subprocess.run([sys.executable, str(TOOL), "status", "--", *other], input=data, capture_output=True)
        self.assertEqual((done.returncode, done.stdout.split()), (0, [b"mine"]))


if __name__ == "__main__":
    unittest.main()
