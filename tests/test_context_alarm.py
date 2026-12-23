import json
import shutil
import subprocess
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "skills/plan-run/hooks/context-alarm.mjs"
# Calls the hook once for each size and prints the messages that it sends to the agent.
DRIVER = """
import { register } from %s
const { sizes, options, agentId } = JSON.parse(process.argv[1])
const sent = []
let used, hook
register((event, handler) => { if (event === 'tool.call') hook = handler }, options)
for (used of sizes) {
  const before = sent.length
  const $ = { session: {
    usage: async () => ({ context: { tokens: used } }),
    append: async row => { sent.push(row.message.content[0].text) },
  } }
  const result = await hook($, { agentId }, async () => 'the result')
  if (result !== 'the result') throw new Error('the result of the tool changed')
}
console.log(JSON.stringify(sent))
"""


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class ContextAlarmTest(unittest.TestCase):
    def messages(self, *sizes, options=None, agent=None):
        data = json.dumps({"sizes": sizes, "options": options, "agentId": agent})
        code = DRIVER % json.dumps(MODULE.as_uri())
        command = ["node", "--input-type=module", "-e", code, data]
        done = subprocess.run(command, capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_warns_once_and_again_after_the_context_was_small(self):
        self.assertEqual(self.messages(1000, None), [])
        (message,) = self.messages(1000, 200000, 210000)
        self.assertIn("200000 tokens", message)
        self.assertIn("Start no new unit", message)
        self.assertEqual(len(self.messages(200000, 5000, 200000)), 2)

    def test_the_limit_can_change_or_turn_the_alarm_off(self):
        self.assertEqual(len(self.messages(6000, options={"context_limit": 5000})), 1)
        self.assertEqual(self.messages(900000, options={"context_limit": 0}), [])

    def test_says_nothing_to_a_worker(self):
        self.assertEqual(self.messages(900000, agent="worker-1"), [])


if __name__ == "__main__":
    unittest.main()
