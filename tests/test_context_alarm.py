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
register((event, handler) => { if (event === 'tool.call') hook = handler; return { catch() {} } }, options)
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
# Calls the hook once with a failure, then its .catch handler with the same
# `next`. That `next` settles on its first call and, when the payload asks
# it, throws on a later call, as the engine replays the settled result. When
# the `.catch` handler throws too, the driver answers the settled result, as
# the skip rule of the engine does. It prints the result, the calls of
# `next`, whether the `.catch` handler ran, and the error that nothing
# answered.
DRIVER_FAILURE = """
import { register } from %s
const { usageFails, replayFails } = JSON.parse(process.argv[1])
let hook, caught
register((event, handler) => {
  if (event === 'tool.call') hook = handler
  return { catch: handler => { if (event === 'tool.call') caught = handler } }
})
let calls = 0, settled = false
const next = async () => {
  if (settled) {
    if (replayFails) throw new Error('next failed on the replay')
    return 'the result'
  }
  calls += 1
  settled = true
  return 'the result'
}
const $ = { session: {
  usage: async () => {
    if (usageFails) throw new Error('the usage failed')
    return { context: { tokens: 900000 } }
  },
  append: async () => {},
} }
let out = null, error = null, caughtRan = false
try {
  out = await hook($, {}, next)
} catch (failure) {
  try {
    caughtRan = true
    out = await caught($, {}, next)
  } catch (caughtFailure) {
    error = String(caughtFailure?.message ?? caughtFailure)
    out = 'the result'
  }
}
console.log(JSON.stringify({ result: out, calls: calls, caughtRan: caughtRan, error: error }))
"""
# Records the events that `register` subscribes, and prints them in order.
DRIVER_EVENTS = """
import { register } from %s
const events = []
register((event, handler) => { events.push(event); return { catch() {} } }, {})
console.log(JSON.stringify(events))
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

    def test_the_module_subscribes_the_compaction_defence_too(self):
        code = DRIVER_EVENTS % json.dumps(MODULE.as_uri())
        command = ["node", "--input-type=module", "-e", code]
        done = subprocess.run(command, capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), ["tool.call", "session.compact"])

    def failure(self, usage_fails=False, replay_fails=False):
        data = json.dumps({"usageFails": usage_fails, "replayFails": replay_fails})
        code = DRIVER_FAILURE % json.dumps(MODULE.as_uri())
        command = ["node", "--input-type=module", "-e", code, data]
        done = subprocess.run(command, capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_a_failure_after_next_keeps_the_result_of_the_tool(self):
        out = self.failure(usage_fails=True)
        self.assertEqual(out["result"], "the result")
        self.assertEqual(out["calls"], 1)
        self.assertTrue(out["caughtRan"])
        self.assertEqual(out["error"], None)

    def test_a_failure_inside_the_handler_keeps_the_result_of_the_tool(self):
        out = self.failure(usage_fails=True, replay_fails=True)
        self.assertEqual(out["result"], "the result")
        self.assertEqual(out["calls"], 1)
        self.assertTrue(out["caughtRan"])
        self.assertEqual(out["error"], "next failed on the replay")
        plain = self.failure()
        self.assertEqual(plain["result"], "the result")
        self.assertFalse(plain["caughtRan"])
        self.assertEqual(plain["error"], None)


if __name__ == "__main__":
    unittest.main()
