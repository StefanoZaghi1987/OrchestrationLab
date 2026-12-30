"""Tests of the compaction defence hook of the package plan-run.

The driver loads the real module, captures the handler of `session.compact`
and the handler of its `.catch`, fakes `$` with a file system in memory, and
reads its payload of JSON from the standard input. The class needs Node.js.
"""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "skills/plan-run/hooks/compaction-defence.mjs"

OPENING_MARK = "Compaction defence: the message that opened the conversation, put back after the summary."
WORDS_MARK = "Compaction defence: the words of the conversation, put back after the summary."
RUN_MARK = "Compaction defence: the state of the run, put back after the summary."
FINAL_SENTENCE = "When this message disagrees with the code, the checks or the files, trust the code, the checks and the files."
NOTHING_LEFT = "Nothing was left out."
ALARM_PREFIX = "Context alarm: this conversation holds about "
SUMMARY_PREFIX = "This session is being continued from a previous conversation"
OPENING_GONE = "the opening message is gone: the transcript begins with the summary of an earlier compaction"
OPENING_ABSENT = "the opening message is gone: the transcript does not begin with the opening message"
BRANCH_CLAUSE = "the state of the run is left out: the branch of the state file is not the branch of this working directory"
DETACHED_CLAUSE = "the state of the run is left out: this working directory has no branch"

# Calls the hook once for the payload, through the failure handler when the
# hook throws or the engine refuses the answer of the hook, and prints made,
# calls, error, called, reason and the text of each message. The fake engine
# validates every row that the hook hands up, the way the program does.
DRIVER = """
import { register } from %s
let text = ''
for await (const chunk of process.stdin) text += chunk
const payload = JSON.parse(text)
let hook = null, caught = null
const on = (event, handler) => {
  if (event === 'session.compact') hook = handler
  return { catch: handler => { caught = handler } }
}
register(on, payload.options)

let calls = 0, made = 0, settled = false, answer = null
const next = async () => {
  if (settled) return answer
  calls += 1
  if (payload.nextFails && calls === 1) throw new Error('next failed on purpose')
  made += 1
  settled = true
  answer = payload.result
  next.called = true
  return answer
}
next.called = false
next.error = null

const files = payload.files ?? {}
const unreadable = payload.unreadable ?? []
const outside = payload.outside ?? []
const joinPath = (folder, path) => (folder.endsWith('/') ? folder : folder + '/') + path
const $ = {
  session: { cwd: async () => payload.cwd },
  fs: {
    read: async path => {
      if (unreadable.includes(path)) throw new Error('unreadable: ' + path)
      if (!(path in files)) throw new Error('missing: ' + path)
      return files[path]
    },
    list: async folder => {
      const names = new Map()
      for (const path of Object.keys(files)) {
        if (!path.startsWith(folder + '/')) continue
        const rest = path.slice(folder.length + 1)
        const name = rest.split('/')[0]
        if (!names.has(name)) names.set(name, { name: name, kind: rest.includes('/') ? 'dir' : 'file', isLink: false })
      }
      for (const one of payload.listExtra ?? []) {
        if (!names.has(one.name)) names.set(one.name, one)
      }
      return [...names.values()]
    },
    exists: async path => path in files && !unreadable.includes(path),
    stat: async (path, how) => {
      const root = outside.includes(path) ? '/elsewhere' : payload.cwd
      const found = { path: path, kind: path in files ? 'file' : 'other', isLink: false }
      if (how?.resolve) found.realPath = joinPath(root, path)
      return found
    },
  },
}

// One row that is not a session message (role user or assistant, a string
// text, and toolUses a list) refuses the whole answer: the failure handler
// runs with next.called true and next.error carrying the reason.
const refuse = answer => {
  if (!answer || answer.skip !== undefined || !Array.isArray(answer.messages)) return null
  const at = answer.messages.findIndex(row =>
    !row || typeof row !== 'object' || (row.role !== 'user' && row.role !== 'assistant') ||
    typeof row.text !== 'string' || !Array.isArray(row.toolUses))
  return at < 0 ? null
    : 'returned messages[' + at + '] that is not a session message: role user or assistant, a string text, and toolUses a list'
}

let out = null, error = null
try {
  out = await hook($, payload.event, next)
  const reason = refuse(out)
  if (reason !== null) {
    next.error = reason
    out = await caught($, payload.event, next)
  }
} catch (failure) {
  try {
    out = await caught($, payload.event, next)
  } catch (caughtFailure) {
    error = String(caughtFailure?.message ?? caughtFailure)
  }
}
console.log(JSON.stringify({ made: made, calls: calls, error: error, called: next.called, reason: next.error, messages: (out?.messages ?? []).map(row => row.text), roles: (out?.messages ?? []).map(row => row.role) }))
"""


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class CompactionDefenceTest(unittest.TestCase):
    def user(self, text, tools=False):
        # A row of a real transcript carries toolUses; the engine's own rows
        # in the result of next(e) carry it too.
        row = {"role": "user", "text": text, "toolUses": []}
        if tools:
            row["toolUses"] = [{}]
            row["toolResults"] = [{}]
        return row

    def assistant(self, text):
        return {"role": "assistant", "text": text, "toolUses": []}

    def copy(self, mark, body):
        """A message that the defence added at an earlier compaction."""
        return self.user("\n".join([mark, NOTHING_LEFT, body, FINAL_SENTENCE]))

    def range_of(self, text):
        """Lines 3 to n-1 of a message of the defence: its range."""
        lines = text.split("\n")
        end = len(lines) - 1
        while end > 0 and lines[end].strip() == "":
            end -= 1
        return "\n".join(lines[2:end])

    def line_two(self, *clauses):
        if not clauses:
            return NOTHING_LEFT
        first = clauses[0][:1].upper() + clauses[0][1:]
        return "; ".join([first] + list(clauses[1:])) + "."

    def message(self, mark, body, *clauses):
        return "\n".join([mark, self.line_two(*clauses), body, FINAL_SENTENCE])

    def payload(self, messages, result=None, options=None, trigger=None, agent=None, next_fails=False, files=None, outside=None):
        event = {"messages": messages}
        if trigger is not None:
            event["trigger"] = trigger
        if agent is not None:
            event["agentId"] = agent
        return {
            "options": options,
            "event": event,
            "result": {"messages": []} if result is None else result,
            "nextFails": next_fails,
            "cwd": "/proj",
            "files": {} if files is None else files,
            "unreadable": [],
            "outside": [] if outside is None else outside,
        }

    def drive(self, payload):
        command = ["node", "--input-type=module", "-e", DRIVER % json.dumps(MODULE.as_uri())]
        done = subprocess.run(command, input=json.dumps(payload), capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def state_text(self, branch="defence-check", run="open", brief_path=None,
                   next_step="give unit 4 to a fresh worker with its brief.",
                   questions="none so far", decisions="the labels of the passages stay fixed once shipped"):
        """A state file in the shape of the template of the skill."""
        brief_path = brief_path if brief_path is not None else "docs/runs/only/run-brief.md"
        next_step = "give unit 4 to a fresh worker with its brief." if next_step is None else next_step
        questions = "none so far" if questions is None else questions
        decisions = "the labels of the passages stay fixed once shipped" if decisions is None else decisions
        return "\n".join([
            "# State: only",
            "",
            "Updated: 2026-12-30 09:00 · Plan: docs/plans/example.md · Run brief: %s · Branch: %s" % (brief_path, branch),
            "",
            "**Run:** %s" % run,
            "",
            "**Last verified commit:** abcdef0 · **Next step:** %s" % next_step,
            "",
            "## Decisions to confirm",
            "",
            decisions,
            "",
            "## Open questions",
            "",
            questions,
        ])

    def brief_text(self, scope="the messages of the defence stay within their shares",
                   limits="two repair attempts for one problem"):
        """A run brief in the shape of the template of the skill."""
        scope = "the messages of the defence stay within their shares" if scope is None else scope
        limits = "two repair attempts for one problem" if limits is None else limits
        return "\n".join([
            "# Run brief: only",
            "",
            "## Choice",
            "",
            "- **Run shape:** coordinated-workers",
            "",
            "## Scope",
            "",
            scope,
            "",
            "## Limits",
            "",
            limits,
        ])

    def run_files(self, name="only", branch="defence-check", run="open", brief_path=None,
                  next_step=None, questions=None, decisions=None, scope=None, limits=None,
                  head="ref: refs/heads/defence-check\n"):
        """The files of exactly one open run: the head, the state file and the run brief."""
        brief_path = brief_path if brief_path is not None else "docs/runs/%s/run-brief.md" % name
        state = self.state_text(branch=branch, run=run, brief_path=brief_path, next_step=next_step,
                                questions=questions, decisions=decisions)
        return {
            ".git/HEAD": head,
            "docs/runs/%s/state.md" % name: state,
            "docs/runs/%s/run-brief.md" % name: self.brief_text(scope=scope, limits=limits),
        }

    def test_tool_rows_are_never_words(self):
        rows = [self.user("", tools=True)]
        out = self.drive(self.payload(rows))
        self.assertEqual(out["error"], None)
        self.assertEqual(out["messages"], [])

    def test_a_system_reminder_inside_a_prompt_comes_back_byte_equal(self):
        reminder = "Solve the task.\n<system-reminder>The checks decide, not the memory.</system-reminder>"
        rows = [self.user("hello"), self.user(reminder), self.assistant("done")]
        out = self.drive(self.payload(rows))
        self.assertEqual(out["messages"][0], self.message(OPENING_MARK, "hello"))
        self.assertIn("User:\n" + reminder, out["messages"][1])

    def test_the_row_of_the_alarm_is_not_words(self):
        rows = [self.user(ALARM_PREFIX + "200000 tokens, and the limit is 200000."), self.assistant("ok")]
        out = self.drive(self.payload(rows))
        joined = "\n".join(out["messages"])
        self.assertNotIn(ALARM_PREFIX, joined)
        self.assertNotIn(OPENING_MARK, joined)
        self.assertIn("Assistant:\nok", joined)

    def test_a_transcript_that_begins_with_a_summary_gives_no_opening(self):
        summary = self.user(SUMMARY_PREFIX + ". The session asked for a defence of its words.")
        rows = [summary, self.user("later question"), self.assistant("answer")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 1)
        words = out["messages"][0]
        self.assertTrue(words.startswith(WORDS_MARK))
        self.assertEqual(words.split("\n")[1], self.line_two(OPENING_GONE))
        joined = "\n".join(out["messages"])
        self.assertNotIn(SUMMARY_PREFIX, joined)
        self.assertIn("User:\nlater question", joined)
        self.assertIn("Assistant:\nanswer", joined)

    def test_a_first_message_with_another_text_becomes_the_opening(self):
        rows = [self.user("Project rules: the checks decide."), self.assistant("read")]
        out = self.drive(self.payload(rows))
        self.assertEqual(out["messages"][0], self.message(OPENING_MARK, "Project rules: the checks decide."))
        self.assertEqual(out["messages"][1], self.message(WORDS_MARK, "Assistant:\nread"))

    def test_each_of_the_three_marks_is_recognized(self):
        # The frame of a copy is dropped and written again. Since unit 2, the
        # range of the opening and of the words is carried over inside the new
        # frame; the range of the part about the run is dropped with the copy
        # and is built again from the files (unit 3 of the plan).
        expected = {
            OPENING_MARK: [self.message(OPENING_MARK, "carried range"), self.message(WORDS_MARK, "Assistant:\nreply")],
            WORDS_MARK: [self.message(OPENING_MARK, "hello"), self.message(WORDS_MARK, "carried range\n\nAssistant:\nreply")],
            RUN_MARK: [self.message(OPENING_MARK, "hello"), self.message(WORDS_MARK, "Assistant:\nreply")],
        }
        for mark in (OPENING_MARK, WORDS_MARK, RUN_MARK):
            with self.subTest(mark=mark):
                rows = [self.user("hello"), self.copy(mark, "carried range"), self.assistant("reply")]
                out = self.drive(self.payload(rows))
                self.assertEqual(out["messages"], expected[mark])

    def test_a_mark_with_a_wrong_last_line_is_words(self):
        fake = WORDS_MARK + "\n" + NOTHING_LEFT + "\nUser:\nstolen range\nThis is not the final sentence."
        rows = [self.user("hello"), self.user(fake), self.assistant("reply")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        self.assertIn("stolen range", out["messages"][1])
        self.assertIn("Assistant:\nreply", out["messages"][1])

    def test_a_copy_with_trailing_blank_lines_is_recognized(self):
        stale = self.copy(WORDS_MARK, "stale range")["text"] + "\n\n"
        rows = [self.user("hello"), self.user(stale), self.assistant("reply")]
        out = self.drive(self.payload(rows))
        self.assertEqual(out["messages"][0], self.message(OPENING_MARK, "hello"))
        words = out["messages"][1]
        self.assertEqual(words, self.message(WORDS_MARK, "stale range\n\nAssistant:\nreply"))
        self.assertFalse(words.endswith("\n"))

    def test_two_copies_of_one_kind_give_one_out_with_the_newest_range(self):
        stale = self.message(WORDS_MARK, "User:\nstale words")
        fresh = self.message(WORDS_MARK, "User:\nfresh words")
        rows = [self.user("hello"), self.user(stale), self.user(fresh), self.assistant("reply")]
        out = self.drive(self.payload(rows))
        words = [one for one in out["messages"] if one.startswith(WORDS_MARK)]
        self.assertEqual(len(words), 1)
        self.assertEqual(words[0], self.message(WORDS_MARK, "User:\nfresh words\n\nAssistant:\nreply"))
        self.assertNotIn("stale words", "\n".join(out["messages"]))

    def test_a_result_fed_back_twice_keeps_the_ranges_byte_equal(self):
        rows = [
            self.user("the rules of the project live in the files"),
            self.assistant("first answer"),
            self.user("second question"),
            self.assistant("second answer"),
        ]
        first = self.drive(self.payload(rows))
        self.assertEqual(len(first["messages"]), 2)
        second = self.drive(self.payload([self.user(text) for text in first["messages"]]))
        third = self.drive(self.payload([self.user(text) for text in second["messages"]]))
        for later in (second, third):
            self.assertEqual(len(later["messages"]), 2)
            self.assertTrue(later["messages"][0].startswith(OPENING_MARK))
            self.assertTrue(later["messages"][1].startswith(WORDS_MARK))
        self.assertEqual(self.range_of(second["messages"][0]), self.range_of(first["messages"][0]))
        self.assertEqual(self.range_of(second["messages"][1]), self.range_of(first["messages"][1]))
        self.assertEqual(self.range_of(third["messages"][0]), self.range_of(second["messages"][0]))
        self.assertEqual(self.range_of(third["messages"][1]), self.range_of(second["messages"][1]))

    def test_a_range_that_quotes_labels_or_marks_comes_back_byte_equal(self):
        quoted = "\n".join([
            "User:",
            "a stretch that quotes the labels of the defence:",
            "User:",
            "and a passage label, Scope:, rides inside the text",
            "",
            OPENING_MARK,
            "",
            "Assistant:",
            "the quoted answer",
        ])
        rows = [self.user("hello"), self.user(self.message(WORDS_MARK, quoted))]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        self.assertEqual(self.range_of(out["messages"][1]), quoted)

    def test_a_subagent_gets_two_messages(self):
        rows = [self.user("brief of the worker"), self.user("first request"), self.assistant("first answer")]
        out = self.drive(self.payload(rows, agent="worker-1", files=self.run_files()))
        self.assertEqual(len(out["messages"]), 2)
        opening, words = out["messages"]
        self.assertTrue(opening.startswith(OPENING_MARK))
        self.assertTrue(words.startswith(WORDS_MARK))
        for text in (opening, words):
            self.assertIn("\n" + NOTHING_LEFT + "\n", text)
            self.assertTrue(text.endswith(FINAL_SENTENCE))
        self.assertNotIn(RUN_MARK, opening + words)

    def test_a_main_conversation_without_a_run_gets_two_messages(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        opening, words = out["messages"]
        self.assertTrue(opening.startswith(OPENING_MARK))
        self.assertTrue(words.startswith(WORDS_MARK))
        for text in (opening, words):
            self.assertIn("\n" + NOTHING_LEFT + "\n", text)
            self.assertTrue(text.endswith(FINAL_SENTENCE))

    def test_the_opening_range_holds_no_user_label(self):
        out = self.drive(self.payload([self.user("the rules of the project live in the files")]))
        self.assertEqual(len(out["messages"]), 1)
        self.assertEqual(out["messages"][0], self.message(OPENING_MARK, "the rules of the project live in the files"))
        self.assertNotIn("User:", out["messages"][0])

    def test_every_stretch_of_the_words_carries_a_label(self):
        rows = [self.user("start"), self.user("first"), self.assistant("second"), self.user("third")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        body = "\n".join(out["messages"][1].split("\n")[2:-1])
        stretches = body.split("\n\n")
        self.assertEqual([one.split("\n")[0] for one in stretches], ["User:", "Assistant:", "User:"])

    def test_a_long_opening_is_cut_at_its_end(self):
        lines = ["rule %d: keep the repository tidy and the checks green" % n for n in range(200)]
        text = "\n".join(lines)
        out = self.drive(self.payload([self.user(text), self.assistant("understood")]))
        opening = out["messages"][0]
        self.assertLessEqual(len(opening), 4000)
        self.assertTrue(opening.startswith(OPENING_MARK))
        self.assertTrue(opening.endswith(FINAL_SENTENCE))
        self.assertIn(lines[0], opening)
        self.assertNotIn(lines[-1], opening)
        mark, line2, rest = opening.split("\n", 2)
        self.assertEqual(line2, self.line_two("the opening message is cut at its end"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertTrue(text.startswith(body))
        self.assertEqual(text[len(body):len(body) + 1], "\n")
        kept = len(body.split("\n"))
        wider = "\n".join([mark, line2, body + "\n" + lines[kept], FINAL_SENTENCE])
        self.assertGreater(len(wider), 4000)

    def test_an_opening_at_the_edge_of_its_share_stays_within_it(self):
        # One line of 3,779 characters makes the whole message 4,001: the cut
        # must drop the line, and a share of one character more would keep it.
        out = self.drive(self.payload([self.user("x" * 3779)]))
        self.assertEqual(len(out["messages"]), 1)
        self.assertLessEqual(len(out["messages"][0]), 4000)

    def test_long_words_lose_the_oldest_stretches_and_keep_the_newest(self):
        rows = [self.user("start")]
        for n in range(6):
            rows.append(self.user("\n".join("old stretch %d, line %d: words of the past" % (n, k) for k in range(30))))
        rows.append(self.assistant("newest answer of the conversation"))
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertLessEqual(len(words), 4000)
        self.assertIn("Assistant:\nnewest answer of the conversation", words)
        self.assertNotIn("old stretch 0,", words)
        mark, line2, rest = words.split("\n", 2)
        self.assertEqual(line2, self.line_two("the oldest words are left out"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertTrue(body.startswith("User:\nold stretch "))
        self.assertTrue(body.endswith("\n\nAssistant:\nnewest answer of the conversation"))

    def test_one_stretch_longer_than_its_share_keeps_its_last_characters(self):
        text = "\n".join("long line %d: this line fills one long answer of the assistant" % n for n in range(300))
        out = self.drive(self.payload([self.user("start"), self.assistant(text)]))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertLessEqual(len(words), 4000)
        self.assertIn("long line 299:", words)
        self.assertNotIn("long line 0:", words)
        mark, line2, rest = words.split("\n", 2)
        self.assertEqual(line2, self.line_two("the oldest words are cut at their start"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertTrue(body.startswith("Assistant:\n"))
        self.assertTrue(body.endswith(text[-40:]))

    def test_a_cut_over_a_carried_range_leaves_whole_labelled_stretches(self):
        carried = "User:\n" + "A" * 900 + "\n\n" + "b" * 2900
        rows = [self.user("hello"), self.copy(WORDS_MARK, carried), self.assistant("newest answer")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertLessEqual(len(words), 4000)
        mark, line2, rest = words.split("\n", 2)
        self.assertEqual(line2, self.line_two("the oldest words are left out"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertEqual(body, "Assistant:\nnewest answer")

    def test_a_carried_stretch_longer_than_its_share_keeps_its_label_and_last_characters(self):
        carried = "User:\n" + "c" * 3000 + "\n\n" + "d" * 3000
        rows = [self.user("hello"), self.copy(WORDS_MARK, carried)]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertLessEqual(len(words), 4000)
        mark, line2, rest = words.split("\n", 2)
        self.assertEqual(line2, self.line_two("the oldest words are cut at their start"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertTrue(body.startswith("User:\n"))
        self.assertTrue(body.endswith("d" * 40))

    def test_a_quoted_label_inside_a_carried_range_moves_the_cut_edge_only_there(self):
        carried = "User:\n" + "f" * 3800 + "\n\n" + "i" * 100 + "\n\nAssistant:\nthe quoted answer"
        rows = [self.user("hello"), self.copy(WORDS_MARK, carried), self.assistant("newest")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertLessEqual(len(words), 4000)
        mark, line2, rest = words.split("\n", 2)
        self.assertEqual(line2, self.line_two("the oldest words are left out"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertEqual(body, "Assistant:\nthe quoted answer\n\nAssistant:\nnewest")
        self.assertNotIn("iiiii", body)

    def test_a_carried_range_that_begins_without_a_label_loses_that_part_first(self):
        carried = "j" * 50 + "\n\n" + "l" * 3000 + "\n\nUser:\n" + "m" * 740
        rows = [self.user("hello"), self.copy(WORDS_MARK, carried), self.assistant("newest")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        mark, line2, rest = words.split("\n", 2)
        self.assertEqual(line2, self.line_two("the oldest words are left out"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertEqual(body, "User:\n" + "m" * 740 + "\n\nAssistant:\nnewest")
        self.assertNotIn("jjjj", body)
        self.assertNotIn("llll", body)

    def test_a_cut_over_a_carried_range_is_byte_equal_over_two_more_round_trips(self):
        carried = "User:\n" + "A" * 900 + "\n\n" + "b" * 2900
        rows = [self.user("hello"), self.copy(WORDS_MARK, carried), self.assistant("newest answer")]
        first = self.drive(self.payload(rows))
        second = self.drive(self.payload([self.user(text) for text in first["messages"]]))
        third = self.drive(self.payload([self.user(text) for text in second["messages"]]))
        for later in (second, third):
            self.assertEqual(len(later["messages"]), 2)
        self.assertEqual(self.range_of(second["messages"][1]), self.range_of(first["messages"][1]))
        self.assertEqual(self.range_of(third["messages"][1]), self.range_of(second["messages"][1]))
        self.assertEqual(self.range_of(third["messages"][1]), "Assistant:\nnewest answer")

    def test_a_transcript_that_fits_says_nothing_was_left_out(self):
        rows = [self.user("short request"), self.assistant("short answer")]
        out = self.drive(self.payload(rows))
        opening, words = out["messages"]
        self.assertEqual(opening.split("\n")[1], NOTHING_LEFT)
        self.assertEqual(words.split("\n")[1], NOTHING_LEFT)

    def test_a_long_transcript_names_the_cuts(self):
        opening_text = "\n".join("opening rule %d: the plan of the project stays in the files" % n for n in range(200))
        stretch = "\n".join("talked line %d: a long exchange about the work" % n for n in range(120))
        rows = [self.user(opening_text)]
        for _ in range(4):
            rows += [self.user(stretch), self.assistant("a short reply")]
        out = self.drive(self.payload(rows))
        opening, words = out["messages"][:2]
        self.assertEqual(opening.split("\n")[1], self.line_two("the opening message is cut at its end"))
        self.assertEqual(words.split("\n")[1], self.line_two("the oldest words are left out"))
        self.assertLessEqual(len(words), 4000)
        self.assertTrue(words.endswith(FINAL_SENTENCE))

    def test_a_transcript_that_gives_no_opening_names_it_without_a_cause(self):
        # A transcript that begins with a copy of the words, then an answer.
        out = self.drive(self.payload([self.copy(WORDS_MARK, "User:\ncarried words"), self.assistant("reply")]))
        self.assertEqual(len(out["messages"]), 1)
        self.assertEqual(out["messages"][0].split("\n")[1], self.line_two(OPENING_ABSENT))
        # A transcript that begins with the row of the context alarm, then words.
        alarm = self.user(ALARM_PREFIX + "200000 tokens, and the limit is 200000.")
        out = self.drive(self.payload([alarm, self.assistant("ok")]))
        self.assertEqual(len(out["messages"]), 1)
        self.assertEqual(out["messages"][0].split("\n")[1], self.line_two(OPENING_ABSENT))
        # A transcript that begins with the summary keeps the clause of today.
        summary = self.user(SUMMARY_PREFIX + ". The session asked for a defence of its words.")
        out = self.drive(self.payload([summary, self.user("later question"), self.assistant("answer")]))
        self.assertEqual(len(out["messages"]), 1)
        self.assertEqual(out["messages"][0].split("\n")[1], self.line_two(OPENING_GONE))

    def test_words_before_the_copy_are_named_as_the_oldest_words_left_out(self):
        rows = [
            self.user("the opening"),
            self.user("a reply lost before the copy"),
            self.copy(WORDS_MARK, "User:\ncarried words"),
            self.assistant("reply after"),
        ]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertEqual(words.split("\n")[1], self.line_two("the oldest words are left out"))
        joined = "\n".join(out["messages"])
        self.assertNotIn("a reply lost before the copy", joined)
        self.assertIn("User:\ncarried words", joined)

    def test_a_cut_with_words_lost_before_the_copy_names_both(self):
        # The carried range is one stretch of 3,800 characters and words sit
        # before the copy: the stretch keeps only its tail, and line 2 must
        # name the loss before the copy and the cut of the stretch.
        rows = [
            self.user("the opening"),
            self.user("a word lost before the copy"),
            self.copy(WORDS_MARK, "User:\n" + "x" * 3800),
        ]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertLessEqual(len(words), 4000)
        self.assertEqual(words.split("\n")[1],
                         self.line_two("the oldest words are left out", "the oldest words are cut at their start"))

    def test_a_summary_with_both_copies_and_prose_names_nothing(self):
        summary = self.user(SUMMARY_PREFIX + ". The session asked for a defence of its words.")
        rows = [
            summary,
            self.copy(OPENING_MARK, "carried opening"),
            self.copy(WORDS_MARK, "User:\ncarried words"),
            self.assistant("reply"),
        ]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        self.assertEqual(out["messages"][0].split("\n")[1], NOTHING_LEFT)
        self.assertEqual(out["messages"][1].split("\n")[1], NOTHING_LEFT)
        self.assertEqual(self.range_of(out["messages"][0]), "carried opening")
        self.assertEqual(self.range_of(out["messages"][1]), "User:\ncarried words\n\nAssistant:\nreply")
        self.assertNotIn(SUMMARY_PREFIX, "\n".join(out["messages"]))

    def test_an_empty_carried_range_is_no_words(self):
        empty = self.copy(WORDS_MARK, "")
        # No prose after the copy: the later-words message does not exist.
        out = self.drive(self.payload([self.user("hello"), empty]))
        self.assertEqual(len(out["messages"]), 1)
        self.assertTrue(out["messages"][0].startswith(OPENING_MARK))
        # With prose, the words message holds the prose alone.
        out = self.drive(self.payload([self.user("hello"), empty, self.assistant("fits")]))
        self.assertEqual(len(out["messages"]), 2)
        self.assertEqual(out["messages"][1], self.message(WORDS_MARK, "Assistant:\nfits"))

    def test_the_added_messages_have_the_role_user(self):
        out = self.drive(self.payload([self.user("hello"), self.assistant("reply")], files=self.run_files()))
        self.assertEqual(len(out["messages"]), 3)
        self.assertEqual(out["roles"], ["user", "user", "user"])

    def test_line_2_joins_several_clauses_with_semicolons(self):
        rows = [self.user("hello"), self.copy(WORDS_MARK, "User:\nold words"), self.assistant(
            "\n".join("long line %d: this line fills one long answer of the assistant" % n for n in range(300)))]
        out = self.drive(self.payload(rows))
        words = out["messages"][1]
        self.assertLessEqual(len(words), 4000)
        self.assertEqual(words.split("\n")[1],
                         "The oldest words are left out; the oldest words are cut at their start.")

    def test_the_built_messages_come_after_the_kept_messages(self):
        result = {"messages": [self.assistant("kept by the harness")]}
        rows = [self.user("hello"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result=result))
        self.assertEqual(len(out["messages"]), 3)
        self.assertEqual(out["messages"][0], "kept by the harness")
        self.assertTrue(out["messages"][1].startswith(OPENING_MARK))
        self.assertTrue(out["messages"][2].startswith(WORDS_MARK))

    def test_a_copy_in_the_result_of_the_harness_is_left_out(self):
        result = {"messages": [self.assistant("kept by the harness"), self.copy(WORDS_MARK, "User:\nstale words")]}
        rows = [self.user("hello"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result=result))
        self.assertEqual(len(out["messages"]), 3)
        self.assertEqual(out["messages"][0], "kept by the harness")
        self.assertTrue(out["messages"][1].startswith(OPENING_MARK))
        self.assertTrue(out["messages"][2].startswith(WORDS_MARK))
        self.assertNotIn("stale words", "\n".join(out["messages"]))

    def test_line_2_speaks_of_this_compaction_only(self):
        stale = "\n".join([WORDS_MARK, self.line_two("the oldest words are left out"), "User:\ncarried words", FINAL_SENTENCE])
        rows = [self.user("hello"), self.user(stale), self.assistant("fits")]
        out = self.drive(self.payload(rows))
        self.assertEqual(len(out["messages"]), 2)
        words = out["messages"][1]
        self.assertEqual(words.split("\n")[1], NOTHING_LEFT)
        self.assertNotIn("the oldest words are left out", words)
        self.assertIn("User:\ncarried words", words)

    def test_the_option_off_adds_nothing(self):
        rows = [self.user("hello"), self.copy(WORDS_MARK, "carried range"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result={"messages": rows}, options={"compaction_defence": False}))
        self.assertEqual(out["error"], None)
        self.assertEqual(out["messages"], [row["text"] for row in rows])

    def test_a_skip_result_passes_through(self):
        rows = [self.user("hello"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result={"skip": "already summarized"}))
        self.assertEqual(out["made"], 1)
        self.assertEqual(out["error"], None)
        self.assertEqual(out["messages"], [])

    def test_the_precompute_trigger_passes_through(self):
        result = {"messages": [self.assistant("kept by the harness")]}
        rows = [self.user("hello"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result=result, trigger="precompute"))
        self.assertEqual(out["messages"], ["kept by the harness"])

    def test_an_empty_transcript_passes_through(self):
        result = {"messages": [self.assistant("kept by the harness")]}
        out = self.drive(self.payload([], result=result))
        self.assertEqual(out["messages"], ["kept by the harness"])

    def test_the_manual_trigger_is_not_a_pass_through(self):
        result = {"messages": [self.assistant("kept by the harness")]}
        rows = [self.user("hello"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result=result, trigger="manual"))
        joined = "\n".join(out["messages"])
        self.assertIn(OPENING_MARK, joined)
        self.assertIn(WORDS_MARK, joined)
        self.assertIn("kept by the harness", joined)

    def test_a_throw_of_next_gives_one_summary(self):
        result = {"messages": [self.assistant("the summary of the harness")]}
        rows = [self.user("hello"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result=result, next_fails=True))
        self.assertEqual(out["made"], 1)
        self.assertEqual(out["error"], None)
        self.assertEqual(out["messages"], ["the summary of the harness"])

    def test_a_throw_after_next_replays_the_result(self):
        result = {"messages": [self.assistant("kept by the harness")]}
        payload = self.payload([self.user("hello")], result=result)
        payload["event"]["messages"] = "not a list"
        out = self.drive(payload)
        self.assertEqual(out["calls"], 1)
        self.assertEqual(out["made"], 1)
        self.assertEqual(out["error"], None)
        self.assertEqual(out["messages"], ["kept by the harness"])

    def test_every_built_row_carries_an_empty_tool_uses_list(self):
        out = self.drive(self.payload([self.user("the request"), self.assistant("the answer")], files=self.run_files()))
        self.assertEqual(out["reason"], None)
        self.assertEqual(out["called"], True)
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        self.assertEqual(out["roles"], ["user", "user", "user"])

    def test_a_refused_answer_replays_the_settled_result_through_next(self):
        result = {"messages": [{"role": "assistant", "text": "the summary of the harness"}]}
        rows = [self.user("hello"), self.assistant("reply")]
        out = self.drive(self.payload(rows, result=result))
        self.assertEqual(out["messages"], ["the summary of the harness"])
        self.assertEqual(out["called"], True)
        self.assertIn("toolUses", out["reason"])
        self.assertEqual((out["calls"], out["made"], out["error"]), (1, 1, None))

    def test_one_open_run_gives_three_messages(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        out = self.drive(self.payload(rows, files=self.run_files()))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        opening, words, run = out["messages"]
        joined = "\n".join(out["messages"])
        for mark in (OPENING_MARK, WORDS_MARK, RUN_MARK):
            self.assertEqual(joined.count(mark), 1)
        for mark, text in ((OPENING_MARK, opening), (WORDS_MARK, words), (RUN_MARK, run)):
            self.assertTrue(text.startswith(mark))
            self.assertEqual(text.split("\n")[1], NOTHING_LEFT)
            self.assertTrue(text.endswith(FINAL_SENTENCE))
        body = "\n".join(run.split("\n")[2:-1])
        self.assertTrue(body.startswith("Next step: give unit 4 to a fresh worker with its brief."))
        at = 0
        for label in ("Open questions:", "Decisions to confirm:", "Scope:", "Limits:"):
            found = body.find(label, at)
            self.assertGreaterEqual(found, 0, label)
            at = found + len(label)
        for content in ("none so far", "the labels of the passages stay fixed once shipped",
                        "the messages of the defence stay within their shares",
                        "two repair attempts for one problem"):
            self.assertIn(content, body)

    def test_no_run_two_runs_a_closed_run_and_a_missing_docs_runs_folder_give_no_part(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        plain = self.drive(self.payload(rows))
        two = dict(self.run_files(name="only"))
        two.update({
            "docs/runs/second/state.md": self.state_text(brief_path="docs/runs/second/run-brief.md"),
            "docs/runs/second/run-brief.md": self.brief_text(),
        })
        cases = [
            ("a missing docs/runs folder", {}),
            ("two runs", two),
            ("a closed run", self.run_files(run="closed by the user, 2026-12-30, the work is merged")),
        ]
        for name, files in cases:
            with self.subTest(case=name):
                out = self.drive(self.payload(rows, files=files))
                self.assertEqual(out["error"], None)
                self.assertEqual(out["messages"], plain["messages"])
                self.assertNotIn(RUN_MARK, "\n".join(out["messages"]))

    def test_a_file_that_cannot_be_read_gives_no_part(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        payload = self.payload(rows, files=self.run_files())
        payload["unreadable"] = ["docs/runs/only/state.md"]
        out = self.drive(payload)
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 2)
        self.assertNotIn(RUN_MARK, "\n".join(out["messages"]))
        self.assertEqual(out["messages"][1].split("\n")[1], NOTHING_LEFT)
        files = dict(self.run_files(name="only"))
        files.update({
            "docs/runs/second/state.md": self.state_text(brief_path="docs/runs/second/run-brief.md"),
            "docs/runs/second/run-brief.md": self.brief_text(),
        })
        payload = self.payload(rows, files=files)
        payload["unreadable"] = ["docs/runs/second/run-brief.md"]
        out = self.drive(payload)
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 2)
        self.assertNotIn(RUN_MARK, "\n".join(out["messages"]))

    def test_a_state_file_on_another_branch_gives_no_part_and_the_words_line_2_names_it(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        out = self.drive(self.payload(rows, files=self.run_files(branch="other-branch")))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 2)
        self.assertNotIn(RUN_MARK, "\n".join(out["messages"]))
        self.assertEqual(out["messages"][1].split("\n")[1], self.line_two(BRANCH_CLAUSE))

    def test_a_worktree_head_is_read_through_the_gitdir_file(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        files = self.run_files()
        del files[".git/HEAD"]
        files[".git"] = "gitdir: ../main/.git\n"
        files["/proj/../main/.git/HEAD"] = "ref: refs/heads/defence-check\n"
        out = self.drive(self.payload(rows, files=files))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        run = out["messages"][2]
        self.assertTrue(run.startswith(RUN_MARK))
        self.assertIn("Next step: give unit 4 to a fresh worker with its brief.", run)

    def test_a_detached_head_gives_no_part(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        head = "0123456789abcdef0123456789abcdef01234567\n"
        out = self.drive(self.payload(rows, files=self.run_files(head=head)))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 2)
        self.assertNotIn(RUN_MARK, "\n".join(out["messages"]))
        self.assertEqual(out["messages"][1].split("\n")[1], self.line_two(DETACHED_CLAUSE))

    def test_a_branch_in_backticks_matches_the_head(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        files = self.run_files()
        lines = files["docs/runs/only/state.md"].split("\n")
        self.assertTrue(lines[2].endswith("Branch: defence-check"))
        lines[2] = lines[2][: -len("defence-check")] + "`defence-check`"
        files["docs/runs/only/state.md"] = "\n".join(lines)
        out = self.drive(self.payload(rows, files=files))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        self.assertTrue(out["messages"][2].startswith(RUN_MARK))

    def test_a_missing_passage_is_left_out_and_the_others_stay(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        files = self.run_files()
        files["docs/runs/only/state.md"] = files["docs/runs/only/state.md"].replace(
            "## Open questions", "## Notes")
        out = self.drive(self.payload(rows, files=files))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        run = out["messages"][2]
        self.assertTrue(run.startswith(RUN_MARK))
        self.assertEqual(run.split("\n")[1], self.line_two("Open questions is missing from its file"))
        body = "\n".join(run.split("\n")[2:-1])
        self.assertNotIn("Open questions:", body)
        for label in ("Next step:", "Decisions to confirm:", "Scope:", "Limits:"):
            self.assertIn(label, body)

    def test_an_empty_section_is_copied_as_it_is(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        out = self.drive(self.payload(rows, files=self.run_files(questions="")))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        run = out["messages"][2]
        self.assertEqual(run.split("\n")[1], NOTHING_LEFT)
        self.assertIn("Open questions:", "\n".join(run.split("\n")[2:-1]))

    def test_a_long_run_keeps_the_next_step_and_loses_the_last_passages(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        decisions = "\n".join("decision line %d: the coordinator holds the shape of the messages fixed" % n for n in range(12))
        scope = "\n".join("scope line %d: the defence keeps the words of the conversation in place" % n for n in range(12))
        limits = "\n".join("limit line %d: the walk over the runs costs wall time only" % n for n in range(12))
        files = self.run_files(decisions=decisions, scope=scope, limits=limits)
        out = self.drive(self.payload(rows, files=files))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        run = out["messages"][2]
        self.assertLessEqual(len(run), 2000)
        self.assertIn("Next step: give unit 4 to a fresh worker with its brief.", run)
        self.assertNotIn("Limits:", run)
        mark, line2, rest = run.split("\n", 2)
        self.assertEqual(mark, RUN_MARK)
        self.assertEqual(line2, self.line_two("Scope is cut at its end", "Limits has no room"))
        body = rest[: -(len(FINAL_SENTENCE) + 1)]
        self.assertTrue(body.startswith("Next step:"))
        self.assertIn("scope line 0:", body)
        self.assertNotIn("scope line 11:", body)
        self.assertNotIn("limit line 0:", body)

    def test_a_run_part_at_the_edge_of_its_share_stays_within_it(self):
        # 1,580 x in the decisions section make the whole message 2,001: the
        # cut must fire, and a share of one character more would keep them.
        rows = [self.user("the request"), self.assistant("the answer")]
        out = self.drive(self.payload(rows, files=self.run_files(decisions="x" * 1580)))
        self.assertEqual(len(out["messages"]), 3)
        self.assertLessEqual(len(out["messages"][2]), 2000)

    def test_three_long_parts_stay_within_the_shares(self):
        opening_text = "\n".join("rule %d of the opening: the plan of the project stays in its files" % n for n in range(140))
        stretch = "\n".join("talked line %d: a long exchange about the work of the run" % n for n in range(120))
        rows = [self.user(opening_text), self.assistant("a short reply")]
        for _ in range(6):
            rows += [self.user(stretch), self.assistant("a short reply")]
        scope = "\n".join("scope line %d: the defence keeps the words of the conversation in place" % n for n in range(12))
        limits = "\n".join("limit line %d: the walk over the runs costs wall time only" % n for n in range(12))
        files = self.run_files(scope=scope, limits=limits)
        out = self.drive(self.payload(rows, files=files))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        opening, words, run = out["messages"]
        self.assertLessEqual(len(opening), 4000)
        self.assertLessEqual(len(words), 4000)
        self.assertLessEqual(len(run), 2000)
        self.assertLessEqual(len(opening) + len(words) + len(run), 10000)
        for text in (opening, words, run):
            self.assertTrue(text.endswith(FINAL_SENTENCE))

    def test_an_absolute_path_a_dotdot_and_a_path_outside_give_no_part(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        cases = [
            ("an absolute path", self.run_files(brief_path="/briefs/run-brief.md"), []),
            ("a dotdot segment", self.run_files(brief_path="docs/../briefs/run-brief.md"), []),
            ("a path outside", self.run_files(), ["docs/runs/only/run-brief.md"]),
        ]
        for name, files, outside in cases:
            with self.subTest(case=name):
                out = self.drive(self.payload(rows, files=files, outside=outside))
                self.assertEqual(out["error"], None)
                self.assertEqual(len(out["messages"]), 2)
                self.assertNotIn(RUN_MARK, "\n".join(out["messages"]))
                self.assertEqual(out["messages"][1].split("\n")[1], NOTHING_LEFT)

    def test_a_run_folder_that_is_a_link_gives_no_part_and_a_healthy_run_beside_it_stays(self):
        rows = [self.user("the request"), self.assistant("the answer")]
        plain = self.drive(self.payload(rows))
        linked = self.payload(rows)
        linked["listExtra"] = [{"name": "linked", "kind": "other", "isLink": True}]
        out = self.drive(linked)
        self.assertEqual(out["error"], None)
        self.assertEqual(out["messages"], plain["messages"])
        self.assertNotIn(RUN_MARK, "\n".join(out["messages"]))
        healthy = self.payload(rows, files=self.run_files())
        healthy["listExtra"] = [{"name": "linked", "kind": "other", "isLink": True}]
        out = self.drive(healthy)
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        self.assertTrue(out["messages"][2].startswith(RUN_MARK))

    def test_a_stale_run_copy_gives_a_run_part_built_from_the_files(self):
        stale = self.copy(RUN_MARK, "Next step: a step of an earlier compaction\n\nScope:\nan old scope")["text"]
        rows = [self.user("the request"), self.user(stale), self.assistant("the answer")]
        out = self.drive(self.payload(rows, files=self.run_files()))
        self.assertEqual(out["error"], None)
        self.assertEqual(len(out["messages"]), 3)
        run = out["messages"][2]
        self.assertTrue(run.startswith(RUN_MARK))
        self.assertIn("give unit 4 to a fresh worker with its brief.", run)
        joined = "\n".join(out["messages"])
        self.assertNotIn("a step of an earlier compaction", joined)
        self.assertNotIn("an old scope", joined)


class AlarmPrefixTest(unittest.TestCase):
    # No guard on Node: it reads the two modules as text only.
    def test_the_prefix_of_the_alarm_is_equal_in_the_two_modules(self):
        alarm = Path(__file__).resolve().parents[1] / "skills/plan-run/hooks/context-alarm.mjs"
        for path in (alarm, MODULE):
            with self.subTest(module=path.name):
                self.assertIn(ALARM_PREFIX, path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
