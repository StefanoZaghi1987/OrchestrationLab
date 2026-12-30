# Specification: the compaction defence

**Status:** built for release 2.1.0, on the branch that carries the work. The proof and the trial of 2026-12-30, judged on the build after the repairs of the review of that day, are described under [What is tested](#what-is-tested). The decision is in [ADR-005](../decisions/ADR-005-the-compaction-defence-keeps-the-words.md); this page turns it into requirements.

## Objective

After a [compaction](../../GLOSSARY.md), the summary is the only copy of the words of the conversation: the harness never keeps the message that opened it, and a summary drops many written rules ([compaction and restoring state](../research/compaction-restore.md)). The compaction defence is a hook of the package `plan-run` that puts the words back, word for word, after every compaction, in the main conversation, in a [subagent](../../GLOSSARY.md) and in a [fork](../../GLOSSARY.md). It acts in every session of Claude Code with the package loaded, not only in a [run](../../GLOSSARY.md) of the package; a run is the session it serves best, because there it also puts back the state of the run for the coordinator session and each [worker](../../GLOSSARY.md). It adds no second note: the words come from the transcript, and the part about the run comes from the state file and the [run brief](../../GLOSSARY.md) that already exist.

**Success** means:

1. After every compaction, the context holds the [opening message](../../GLOSSARY.md) and the later words of the user and of the assistant, once, word for word, as far as the cap allows; line 2 of each message names what was left out.
2. In the main conversation, when exactly one run is open, the context also holds the next step, the open questions, the decisions to confirm, the scope and the limits, taken from the files, as far as the cap allows; line 2 names what was left out.
3. All that the defence adds at one compaction stays within 10,000 characters.
4. One option turns the defence off; with it off, a compaction works exactly as before.
5. A failure of the defence changes nothing else: the summary arrives as the harness made it, and the context alarm keeps working.

## Assumptions

1. The package is loaded as a [plugin](../../GLOSSARY.md), and a [mod](../../GLOSSARY.md) registers a hook with `register(on, options)`. The event `session.compact` is known only from the type declarations of the installed program and the changelog; the public page of the module API does not describe it ([compaction hooks](../research/compaction-hooks.md)).
2. The field test showed, on version 2.1.358, on Windows, in headless runs, with the trigger `auto` only ([tested](../research/compaction-hooks.md#tested)): the event ran at every automatic compaction, in the main conversation and in a subagent; `messages` held the whole transcript; in each run, the first transcript began with the opening message, character for character, and every later transcript began with the summary of the earlier compaction; the harness returned the summary and sometimes the last call of a tool with its result, and never kept the opening message; a message handed up with `role`, `text` and an empty `toolUses` list became part of the conversation, and the harness did not keep it at the next compaction.
3. So the hook must add its text again at every compaction, and drop the copies that the transcript holds. What the event does on the triggers `manual`, `plugin` and `precompute` was not tested. Acting on them the same way is a judgement.
4. The cap of 10,000 characters comes from the decision in [ADR-005](../decisions/ADR-005-the-compaction-defence-keeps-the-words.md). The shares of the three messages are a judgement of this specification, not a measured number. The documented cap of the harness, above which hook text is saved to a file and replaced by a path with a preview, is about the output of command hooks ([compaction hooks](../research/compaction-hooks.md)); taking it as a measure here is a judgement.
5. An open run has a [state file](../../templates/state.md) in `docs/runs/<name>/`. The first version reads `docs/runs/*/` only; the skill also says "or where the project says", and a project that keeps its state files in another folder gets the words but no part about the run. Line 3 of the state file names the run brief (`Run brief: <path>`) and the branch (`Branch: <branch>`), the line that starts with `**Run:**` says whether the run is open, and the line with `**Next step:**` holds the exact next action. The state file has the sections `## Decisions to confirm` and `## Open questions`; the [run brief](../../templates/run-brief.md) has the sections `## Scope` and `## Limits`.
6. The method does not change: the state file stays updated after each unit, and the rule to read the run brief and the state file again stays ([ADR-005](../decisions/ADR-005-the-compaction-defence-keeps-the-words.md)).
7. The `.catch` on a registration was not in the field test: a hook that fails was not tried. The declarations say that the handler of the `.catch` runs when the hook throws or overruns its budget, and that its answer stands as the result of the hook. The behaviour is wider than the declarations say: the handler also runs when the engine refuses the hook's answer; it receives the event; the reason of the refusal is readable at `next.error`; `next(e)` replays the result already settled. The refusal, the replay and the throw after `next(e)` were seen in real sessions on 2026-12-30 ([tested](../research/compaction-hooks.md#tested)); the budget and the grace were not.
8. In the field test, the first message of the first transcript of each run was the opening message of the user, with nothing added; the first message of every later transcript was the summary of the earlier compaction. A session that starts in another way, or that is resumed, was not tested.
9. The field test ran no `$.fs` function that lists a folder; that the hook can list `docs/runs` this way was a judgement from the declarations, and the built defence walked the folder in a real session on 2026-12-30 ([tested](../research/compaction-hooks.md#tested)).
10. The field test saw two messages that a hook built come back once each, one of the user and one of the assistant. That three built messages of the user join the conversation and come back once each was a judgement, and the built defence showed it in a real session on 2026-12-30 ([tested](../research/compaction-hooks.md#tested)); [Done when](#done-when) covers it.

## The parts

| Part | What it is |
|---|---|
| **The event** | `session.compact` of the mod API. The hook subscribes once and acts at every compaction |
| **The hook** | One new module in `skills/plan-run/hooks/`, next to the context alarm. `hooks.json` names one module, `./context-alarm.mjs`; that module imports `register` from `./compaction-defence.mjs` and subscribes both hooks, the alarm on `tool.call` and the defence on `session.compact`, each on its own statement with its own `.catch`. The file of the defence has no imports and one exported `register(on, options)`. At run time a failure inside one registration leaves the other standing. A failure to load the module stops both hooks |
| **The option** | `compaction_defence`, a `userConfig` entry of `plugin.json`: type `boolean`, default `true`. The cap of 10,000 characters has no option in this version |
| **The messages** | At most three messages of the user, added after the summary: [the form](#the-messages). The opening message and the later words come back in the main conversation, in a subagent and in a fork; the part about the run comes back in the main conversation only |
| **The part about the run** | Five passages from the state file and the run brief, in their own message: [the part about the run](#the-part-about-the-run) |

## At every compaction

| Step | What the hook does |
|---|---|
| 1 | Calls `next(e)`, and the harness makes the summary |
| 2 | Returns the result of the harness unchanged when one of the [pass-through cases](#when-the-hook-returns-the-result-of-the-harness-unchanged) holds |
| 3 | Finds its own copies by their frame, [recognition](#the-messages): role `user`, no tool blocks, first line one of the three marks, last non-empty line the final sentence. Leaves every copy out of the result; when the transcript holds two copies of one kind, the newest range wins |
| 4 | Collects the words for the later-words message under [what counts as words](#what-counts-as-words). When a words copy exists: the range that the copy holds comes first, then the prose of the transcript after the copy. When none exists: the opening message first, then the prose after it |
| 5 | Builds the [part about the run](#the-part-about-the-run) when `agentId` is absent and exactly one run is open. In a subagent or a fork, this message is absent |
| 6 | Builds the messages, each within its share of [the cap](#the-cap): the opening message 4,000 characters, the later words 4,000, the part about the run 2,000 |
| 7 | Adds the messages at the end of the messages of the harness. The result holds exactly one opening message, exactly one later-words message when there are words, and at most one message about the run |
| 8 | Returns the result. The registration carries, on the same statement, `.catch(($, e, next) => next(e))`: when the hook fails, the summary still goes out ([the failure](#when-the-hook-returns-the-result-of-the-harness-unchanged)) |

## The messages

The added messages have the role `user` and are built from their text and an empty `toolUses` list: the program refuses a handed-up row whose `toolUses` is not a list ([tested](../research/compaction-hooks.md#tested)).

**The three messages.** The hook adds at most three messages of the user: the opening message; the later words; the part about the run. The opening message exists in a subagent and in a fork too, where it holds the brief of the subagent. The part about the run exists only in the main conversation, and only when exactly one run is open. The later-words message exists whenever there are words. From the second compaction on, the opening message can only come from the copy of an earlier compaction, so it carries a frame of its own.

**The marks.** Each message starts with its own [mark](../../GLOSSARY.md), a fixed sentence: the opening message with `Compaction defence: the message that opened the conversation, put back after the summary.`; the later words with `Compaction defence: the words of the conversation, put back after the summary.`; the part about the run with `Compaction defence: the state of the run, put back after the summary.` The three marks and the final sentence are permanent once shipped: an older copy must always be recognized.

**The shape.** Every message of the defence has this shape, and the shape is positional:

- Line 1 is the mark of the message.
- Line 2 says what was left out, and is always there. It is `Nothing was left out.`, or one clause for each loss, separated by semicolons; passages that share a loss share one clause, with their labels joined by `and`: `The opening message is cut at its end; the oldest words are left out; Open questions and Limits have no room.` When there is no opening message to send, because it was unrecoverable ([the summary of an earlier compaction](#the-second-compaction-and-the-later-ones)) or the defence was off at an earlier compaction, line 2 of the later-words message says so. In any other state where the transcript gives no opening message, line 2 says that it is gone, without a cause.
- Lines 3 to n-1 hold the range of the message.
- Line n is the final sentence: `When this message disagrees with the code, the checks or the files, trust the code, the checks and the files.`

```text
Compaction defence: the message that opened the conversation, put back after the summary.
Nothing was left out.
<the opening message, whole or cut>
When this message disagrees with the code, the checks or the files, trust the code, the checks and the files.
```

```text
Compaction defence: the words of the conversation, put back after the summary.
The oldest words are left out.
User:
<a later message of the user>

Assistant:
<the prose of the assistant>
When this message disagrees with the code, the checks or the files, trust the code, the checks and the files.
```

```text
Compaction defence: the state of the run, put back after the summary.
Open questions and Limits have no room.
Next step: <the exact next action>

Open questions:
<the section, without its heading>

Decisions to confirm:
<the section, without its heading>

Scope:
<the section, without its heading>

Limits:
<the section, without its heading>
When this message disagrees with the code, the checks or the files, trust the code, the checks and the files.
```

**The ranges.** The range of the opening message is the opening text alone, with no role label. The range of the later words is words only: each stretch carries its label on its own line before it, `User:` or `Assistant:`. The range of the part about the run holds the five passages with their labels, in their order. The labels `User:` and `Assistant:` live only in the range of the later words; the opening message and the part about the run carry no role label. No notice of a cut or an absence ever enters a range: the notices live in line 2 only.

**Recognition.** A message is a copy of the defence when its role is `user`, it carries no tool blocks, its first line is equal to one of the three marks, and its last non-empty line is the final sentence. Its kind comes from its mark. A message that starts with a mark but fails the frame is words.

## What counts as words

No field of a message separates a prompt, a summary, a message of a hook, a fork row or a command: the hook reads only `role`, `text`, the tool blocks and the opaque `handle`.

- **Words.** A message is words when its role is `user` or `assistant`, its text is not empty, and it is not a copy of the defence. Tool results are never words: a row that carries tool blocks has empty text.
- **The message of the context alarm.** A message of the user whose first line starts with `Context alarm: this conversation holds about ` is not words. The alarm writes its message again when the use of context passes the limit again. The prefix lives as a constant at the top of each of the two modules, and one test holds the two constants equal.
- **The summary of an earlier compaction.** When the transcript holds no copy and its first message starts with `This session is being continued from a previous conversation`, that message is the summary of an earlier compaction, not the opening message. The hook skips it. The opening message is then unrecoverable: the harness never keeps it. The sentence is the wording of the engine, seen on 2.1.358; the skip rests on it, so it is brittle. The skip was seen in a real session on 2026-12-30, in every transcript that began with the summary of an earlier compaction ([tested](../research/compaction-hooks.md#tested)). If the wording changes, the hook acts as before and the label can be false.
- **Everything else.** Prompts, commands, system reminders riding inside a text, and fork rows come back as words, with the label of their role. That text of other hooks or of the harness comes back as words is a judgement: no field tells them apart.

Whether a `data` field on a built message survives a compaction is the one test that could replace the constants of the alarm and of the summary. It is a probe for a later release, not for 2.1.0 ([What the build touches](#what-the-build-touches)).

## The cap

- **One cap.** All that the defence adds at one compaction stays within 10,000 characters, as [ADR-005](../decisions/ADR-005-the-compaction-defence-keeps-the-words.md) decides.
- **Three fixed maxima.** Each message has a fixed share, measured over its whole text, mark, line 2, range and final sentence included: the part about the run 2,000 characters, the opening message 4,000, the later words 4,000. The three shares sum to 10,000, so the total stays within the cap with no rule of its own, whatever the engine counts. No share lends room to another. The shares are a judgement.
- **The cut side of each message.** The opening message is cut at its end, at the last whole line that fits its share. The later words are cut at their start: whole labelled stretches are dropped from the oldest end until the range fits; one stretch longer than the whole share is cut at the share, and the cut is named in line 2. The part about the run is cut at its end after the next step: passages are kept in order while they fit, the passage where the share ends is cut at its end, and the passages after it are left out.
- **A long run.** Under a long run the newest words stay, the next step stays, and the opening message keeps its start. The shares fix the priority; no rule moves room from one message to another.
- **Line 2.** A transcript that fits gives `Nothing was left out.` in all three messages. A long one names every cut and absence that this page gives to line 2, and never makes a false promise.

## The second compaction and the later ones

- The field test showed that the harness does not keep the messages of the hook: the transcript of the next compaction holds the copies, but the harness returns only the summary ([tested](../research/compaction-hooks.md#tested)). So the words must come back again, and the copies are the only place that still holds the older ones.
- **Carrying.** At the next compaction the hook takes each carried range as lines 3 to n-1 of its copy, as they are, byte for byte, never re-assembled. The opening range comes back as the opening message again. The words range comes back first, and the prose after the copy is appended to it with its labels. The copy of the part about the run is dropped whole and rebuilt from the files. Words that sit in the transcript before the newest copy are left out, and line 2 names the loss with the clause of the oldest words. Line 2 and the final sentence of a copy are dropped and written again: line 2 speaks of this compaction only, and losses of earlier compactions stay lost and are not named again.
- No rule of the hook reads inside a carried range. The one exception is the cut at the start of the later words ([the cap](#the-cap)), which may read the first line after each blank line of its own range to tell where a stretch starts; a quoted label there can move that cut edge only.
- **The summary of an earlier compaction.** When the transcript holds a copy, the summary of the last compaction sits before it, so it never comes back as a word. When the transcript holds no copy and its first message starts with the summary's opening sentence ([what counts as words](#what-counts-as-words)), the hook skips it: the words of before that compaction are gone, and line 2 of the later-words message says so. When the defence was off, or the event did not run, at an earlier compaction, the transcript holds no copy, and the hook keeps the words that the transcript still holds.
- **One copy of a kind.** The transcript holds one copy of a kind or none. The hook leaves every copy out and adds its own, so the result holds exactly one opening copy, exactly one later-words copy when there are words, and at most one copy of the part about the run; the newest range wins.

## The part about the run

This message exists only in the main conversation (`agentId` absent), and only when exactly one run is open.

**A run is open** when all of this holds:

1. A folder in `docs/runs/` of the working directory holds a file `state.md` that can be read.
2. The text after `**Run:**` in it, trimmed and in lower case, starts with `open`.
3. The branch that the state file names is the branch checked out of the working directory. When it is not, there is no part about the run, and line 2 of the later-words message says so. How the working directory's branch is read, also in a worktree, is a decision of the [plan](plan-run.md) of the build.
4. The run brief that line 3 of the state file names exists and can be read, and the path of it stays inside the working directory: see [Paths](#paths).

The hook lists the folders of `docs/runs` with `$.fs.list`, and reads the state files and the run briefs with `$.fs.read`, each run brief after the check of [Paths](#paths). A `docs/runs` folder that is missing or cannot be read counts as no run open.

When no run is open, when more than one is open, or when a file of a candidate run cannot be read, the part is absent, and the hook says nothing about it: no error, no message. The absence is the normal case in most sessions.

**Missing passages.** A passage whose source line or section is absent is left out, with its label; the other passages stay, and line 2 names what was left out. Nothing throws.

### Paths

A relative path in a state file or in a run brief starts from the working directory, which is the root of the project; the [templates](../../templates/README.md) say so: write paths relative to the root of the project, with `/`. A path that is absolute, or that holds a `..` segment, gives no part of the run. Before the read, `$.fs.stat(path, { resolve: true })` gives the real path of the file, and the part about the run is built only when the working directory's own resolved path, from `$.session.cwd()`, is a prefix of it. A path that resolves outside the working directory gives no part of the run. Only `stat` follows a link out of the folder; a run folder that is itself a link reads as `other` in a listing and is skipped.

With exactly one open run, the message has five passages, in this order, each copied as it is:

| Passage | Source |
|---|---|
| `Next step:` | The text after `**Next step:**` on its line in the state file |
| `Open questions:` | The section `## Open questions` of the state file, without its heading |
| `Decisions to confirm:` | The section `## Decisions to confirm` of the state file, without its heading |
| `Scope:` | The section `## Scope` of the run brief, without its heading |
| `Limits:` | The section `## Limits` of the run brief, without its heading |

A section runs to the next line that starts with `## `, or to the end of the file, without its heading, with trailing blank lines dropped. A section that holds no entry is copied as it is: whatever the project wrote under the heading, one line or a table, goes into the message.

**Cost.** The reads cost wall time only. The hook has 10 seconds of its own time per event, and the clock stops while it waits on `next` or on `$`, so a long `docs/runs` folder makes the compaction slower, not less reliable.

## When the hook returns the result of the harness unchanged

- The option `compaction_defence` is `false`.
- The harness answered `{ skip }`.
- The trigger is `precompute`: its result installs nothing, and the field test never saw it. Acting on it the same way is a judgement. What the engine does with a kept result of `precompute` at the next compaction, and whether the hook is called again then, is unknown; the words of that cycle can be missing.
- The transcript holds no message: there is nothing to keep.
- The hook itself fails. The registration carries, on the same statement: `.catch(($, e, next) => next(e))`. When the hook failed after `next(e)`, the call replays the result already settled, and the harness does not summarize twice. When it failed before, the call makes the summary once. The handler also runs when the hook overruns its budget: 10 seconds of its own code per event, 40 in a build without JIT; the clock stops while it waits on `next` or `$`. The handler has a grace of its own, 1 second or 15. Past the grace the hook is absent, and the engine runs `next(e)` on its behalf: the summary goes out. The refusal of an answer, the replay of the settled result and the throw after `next(e)` were seen in real sessions on 2026-12-30; the budget and the grace were not ([tested](../research/compaction-hooks.md#tested)).

In this release the context alarm carries the same `.catch` on its registration, with its own test. The alarm calls `next(e)` before it reads the usage, so a failure of the alarm leaves the result of the tool untouched. The two modules of the package follow one failure standard.

## What is tested

The [field test](../research/compaction-hooks.md#tested), on 2.1.358, on Windows, in headless runs, with the trigger `auto`; the runs of the built defence of 2026-12-30, in headless sessions with the package loaded as a plugin, on the same version and system. The verdicts come from the second round of that day, run on the build after the repairs of the review; the first round and the attempt that ended early are in the same record:

- The event ran at every automatic compaction, in the main conversation and in a subagent.
- Two messages that a hook built came back once each, one of the user and one of the assistant.
- The transcript held one copy of the hook's text, and the harness never kept it.
- In each run, the first transcript began with the opening message, and the later transcripts began with the summary.
- A row of a hook's answer needs a `toolUses` list: the program refused a row without it (2026-12-30).
- The built defence put its three messages back at every compaction of the main conversation, and its two at the compaction of a subagent, and the part about the run was equal to the files of the run (2026-12-30).
- A hook that threw after `next(e)` gave one summary, once, and the session went on (2026-12-30).
- The context alarm answered its own event in the same sessions (2026-12-30).

Not tried:

- The triggers `manual`, `plugin` and `precompute`.
- A session that is resumed, or starts in another way, and the first message of an interactive session.
- A fork.
- A Team or Enterprise login: the official documentation lists `session.compact` among the events whose hooks of a user's mod a built-in guard passes over on such a login (or on a machine with managed settings), so the defence does not run there unless the package counts as the organization's own or the guard is removed; the note in `/plugin` names it. The alarm keeps working there; that was not tried.
- What the budget of a hook does under load, and the grace of a hook. The value that a handler of this build reads is on the page of the harness.
- What the added text gives to the model beyond the rules of the trial.

## What the build touches

| File | What changes |
|---|---|
| `skills/plan-run/hooks/compaction-defence.mjs` | New. One ES module, no imports, `register(on, options)` |
| `skills/plan-run/hooks/context-alarm.mjs` | Gains the `.catch` on its registration, the prefix of its message as a constant at the top of the file, and the import of the defence, whose `register` it calls to subscribe `session.compact`, and nothing else |
| `skills/plan-run/hooks/hooks.json` | Names `./context-alarm.mjs` alone: the module it names imports the defence and subscribes both hooks |
| `skills/plan-run/.claude-plugin/plugin.json` | The option `compaction_defence` as a `userConfig` entry (type `boolean`, default `true`), the `engines` range `>=2.1.333`, and the version 2.1.0 |
| `tests/test_compaction_defence.py` | New. The tests below |
| `tests/test_context_alarm.py` | Two cases beside the existing ones: a driver whose `$.session.usage` rejects after `next(e)` resolved — the result of the tool comes back unchanged and `next` was called once; a throw inside the `.catch` handler itself — the result of the tool still stands |
| `trials/plan-run/run.py` | The window of compaction as an option of a case, a way to turn the defence off, and a budget for two compactions |
| `trials/plan-run/cases/` | The trial case of [Done when](#done-when), with the command that checks it |
| `docs/specs/plan-run.md` | The lines that name the parts of the skill name the defence too |
| `docs/method/context.md` | The sentence "Losses can add up" gains the condition "in a harness that puts nothing back", and the fact that a harness can put the words back goes next to it. No product details |
| `docs/method/state-and-recovery.md` | The row "The context was compacted" gains the same fact. No product details |
| `docs/harnesses/claude-code.md` | A section on the defence, next to [the context alarm](../harnesses/claude-code.md#the-context-alarm): it acts in every session with the package loaded, not only in a run; a fork acts like a subagent, and it was not tried; a sentence on the built-in guard: where it loads (a Team or Enterprise login, or managed settings), it passes over the defence's event for a user-installed package, the defence is off there, the note in `/plugin` names it, and installing the package as the organization's own turns it on; how the defence relates to the `SessionStart` recipe, and that both can stay; what an old build does; the budget of a hook; the wording of the summary is brittle, and the skip of it was seen live on 2026-12-30; the Team and Enterprise login was not tried; the result of the trial of [Done when](#done-when) |
| `README.md` | The table of what the package gives gains the defence, and the minimum version becomes 2.1.333 or later |
| `AGENTS.md` | The line that lists what the skill holds names the defence |
| `docs/README.md` | The row of the skill names the defence |
| `CHANGELOG.md` | The entry of release 2.1.0 |
| `SECURITY.md` | A row for the new module: it reads the transcript, the state files of `docs/runs/*/` and the run briefs that they name; it writes nothing and starts nothing. The row of the alarm keeps its meaning |
| `docs/roadmap.md` | The list of the tools gains the defence; a line names the probe of the `data` field for a later release; a line names the trial on a Team or Enterprise login, with the check of the first message of an interactive session |

After a change to `docs/method/` or `docs/harnesses/`, the copies in the skill are made again with `python tools/build_skill.py`. The `hooks/` folder and `.claude-plugin/` are not copies.

## Structure

```text
skills/plan-run/
  hooks/
    context-alarm.mjs       the context alarm
    compaction-defence.mjs  the compaction defence
    hooks.json              names the context alarm
  .claude-plugin/
    plugin.json             the option, the engines range and the version 2.1.0
tests/
  test_compaction_defence.py
trials/plan-run/
  run.py                    runs the trial cases
  cases/                    one case with two compactions
```

## Commands

```shell
python tools/check_docs.py
python -m unittest discover tests
python tools/build_skill.py --check
```

## Style

The module follows the conventions of the context alarm: an ES module in `.mjs`, one exported `register(on, options)`, one registration with a `.catch` — new in this module, and the context alarm gains the same in this release — and comments that say what the code cannot say about itself. The module itself imports nothing; the context alarm imports its `register` to subscribe both hooks. The three marks, the labels, the sentences of line 2, the final sentence and the prefix of the alarm's message are constants at the top of the file. It runs where Claude Code runs mods, and it needs no package.

## Tests

They follow the pattern of `tests/test_context_alarm.py`: the driver loads the real module, captures the handler for `session.compact`, fakes `$` with a `fs` that holds its files in a map in memory, and sends one payload of JSON. The class is skipped when Node is absent.

- Provenance: a payload whose user rows hold only tool results gives no words part; a payload with a system reminder inside a prompt comes back byte-equal inside the words; a message whose first line starts with the prefix of the alarm is not words.
- The summary: a transcript without a copy whose first message starts with the summary's opening sentence gives no opening message and no false label; a first message with another text becomes the opening message.
- The constants: one assertion reads both module files as text and holds the prefix of the alarm equal in the two.
- The frame: each of the three marks is recognized; a message that starts with a mark but ends with another line comes back as words; a copy with trailing blank lines is still recognized.
- The count of the messages: a main conversation with one open run gives three messages; a subagent gives two; a main conversation with no open run gives two. Each message starts with its mark, holds line 2, and ends with the final sentence.
- The labels: the opening range holds no `User:` line written by the hook; every stretch of the words carries `User:` or `Assistant:`; the five passages carry their labels.
- The cap: three long parts give three messages of at most 4,000, 4,000 and 2,000 characters, 10,000 in total, each ending with the final sentence; a long opening loses its last lines and keeps its first; long words lose the oldest stretches and keep the newest; a long run keeps the next step whole and loses the last passages.
- Line 2: a transcript that fits gives `Nothing was left out.` in all three messages; a long one names every cut and absence; the case without an opening message names it in the later-words message.
- The round trip: a result fed back as input twice gives ranges byte-equal both times; a range that quotes a passage label, `User:`, or a mark comes back byte-equal.
- The copies: a transcript that holds two copies of one kind gives one out, with the newest range; a stale copy gives a part about the run built from the files.
- The pass-through cases: the option off, `{ skip }`, the trigger `precompute`, and an empty transcript give the result of the harness unchanged.
- The failure: a driver whose `next` counts its calls and carries `called` and `error`: a throw after `next(e)` resolves gives the result of the harness and one call; a throw before it gives one summary.
- The option: with `compaction_defence` set to `false` in `options`, the defence adds nothing, as `test_the_limit_can_change_or_turn_the_alarm_off` does for the alarm.
- The part about the run: with one open run in a temporary `docs/runs`, the five passages are in the message; with no run, two runs, a closed run, a state file or a run brief that cannot be read, or a `docs/runs` folder that is missing, the part is absent; a state file that names another branch gives no part, and line 2 of the later-words message says so; a passage with a missing source line is left out with its label, and the others stay.
- The paths: a run brief named with an absolute path, with a `..` segment, or with a path that resolves outside the working directory gives no part of the run.
- A subagent and a fork: with `agentId` set, the words come back and the part about the run is absent.

## Boundaries

What the defence does not do:

- It writes no file and stores nothing outside the messages.
- It does not block, delay or guide a compaction: it changes neither `instructions` nor the messages that the harness summarizes, and it does not summarize.
- It puts back no output of a tool, and no part about the run in a subagent or a fork.
- It reads nothing outside the working directory: the transcript, `docs/runs/*/state.md`, and the run briefs that they name, held to the working directory as [Paths](#paths) says.
- It does not replace any rule of the method: the state file stays updated after each unit, and the agent still reads the run brief and the state file after a compaction.
- It does not warn the agent: that stays with the context alarm.
- **Always:** say on the harness page what was tested and what was not; run both checks and `python tools/build_skill.py` after a change to a page or a script.
- **Ask first:** another option (for the cap, or for the folder of the state files), another source for the words, or a change to the form of the messages. The marks, the labels, the final sentence and the order of the passages do not change once shipped: an older copy must always be recognized.
- **Never:** write a file, change the summary or `instructions`, block a compaction, or say "tested" where nothing was tried.

## Done when

1. The tests pass: `python -m unittest discover tests` on Windows, Linux and macOS, in CI.
2. `python tools/check_docs.py` prints 0 problems.
3. `python tools/build_skill.py --check` passes: the copies are fresh.
4. One headless run with the built package, in a project with exactly one open run: at an automatic compaction in the main conversation, the three messages come back — the opening message, the later words and the part about the run with its five passages — once each, and the run goes on; at a compaction in a subagent, the two messages come back. The walk over `docs/runs` runs in that project. One run of the same session has a hook that throws after `next(e)`: one summary arrives, once, and the run goes on.
5. The trial of `trials/plan-run/` runs once before the release, outside the continuous integration: one case, two compactions at a window of 100,000 tokens, the same case twice, with the defence off and on. The command of the case checks: the three messages after each compaction; the words equal, character for character, across the compactions; the part about the run present and equal to the state file; the rules that the opening message plants, asked for by the last request of the case, in the answer with the defence on. It counts how many times the model starts the old request again, with the defence off and on. The page of the harness says the result.
6. The pages say only what was tried.
