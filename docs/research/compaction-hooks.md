# What can a script do before and after a compaction in Claude Code, in the main conversation and in a subagent?

Researched: 2026-12-29

Reference version: 2.1.358. The event `session.compact` was run in a session on 2026-12-29: see [Tested](#tested). Every other claim is documented behaviour or comes from source code, and each finding says how its source was read.

## Short answer

A script can do four things. Before the compaction, it can guide the summary. After the compaction, it can read the summary and add text to the new context. With the module API of plugins (a "mod"), it can also change the new conversation itself. The events run for the main conversation and also when a subagent compacts its own conversation.

Claude Code loads again by itself the instruction files, the rules without a path filter, auto memory and the paths of five recent files. It does not load again the first request or the later messages of the user. Text that a hook added before is only summarised.

## Findings

### 1. The classic events (documented)

- **`PreCompact`** runs before the compaction, with the matchers `manual` and `auto`. Its standard output becomes the instructions for the summary. Claude Code cuts it at 10,000 characters and adds a marker. Exit code 2 or `"decision": "block"` blocks the compaction. When an automatic compaction must recover from a full context, a block makes the request fail [S1]. The cap of 10,000 characters arrived in 2.1.314 [S3].
- **`PostCompact`** runs after the compaction and receives `compact_summary`. It cannot decide anything [S1]. It exists since 2.1.76 [S3].
- **`SessionStart`** with the matcher `compact` runs after every compaction, automatic or manual. Its output joins the new context [S1]. Above 10,000 characters, Claude Code saves the text to a file and gives the path with a preview of 2,000 characters, since 2.1.89 [S3].
- **The guide of the vendor** recommends the same: a `SessionStart` hook with the matcher `compact`, and "any command that produces dynamic output" [S8].
- **Subagents.** Since 2.1.323, `PreCompact`, `PostCompact` and the `SessionStart` after a compaction receive `agent_id` and `agent_type` "when a subagent compacts" [S3]. A subagent compacts its own conversation, and its definition can set `autoCompactWindow` to compact earlier [S3][S4].
- **Headless runs.** `claude -p` loads plugins and their hooks as an interactive session does. `--bare` turns them off [S5].

### 2. The module API: the event `session.compact` (strong, source code and a test)

- The input has `trigger` (`manual`, `auto`, `plugin` or `precompute`), `instructions`, `messages` and `agentId`. The field `agentId` names the loop that compacts: "for a subagent's or a fork's own transcript; absent for the main conversation". The field `messages` is "the transcript being compacted" [S2].
- The hook can "Rewrite `instructions` or `messages` on the way down, the messages on the way up, or answer `{ messages }` of your own". With `{ skip: reason }` it leaves the conversation as it is [S2].
- The result is `{ messages }`: "from core, its summary and the messages it kept; from a hook, whatever it hands up" [S2]. So a hook can add messages after the summary.
- The changelog agrees. In 2.1.333 it fixed a case where "a mod's `session.compact` hook replaced an auto-compaction". In 2.1.347 it fixed "messages that a compaction hook removed" [S3].
- A message of that list has a `role`, a `text` and its tool blocks. A hook can build one from the role and the text alone [S2].
- A second event, `prompt.context`, gives the conversation the blocks that travel with its first message. A block of a plugin "reaches the model in one copy, made when the conversation holds none (first request, after a compaction)" [S2].
- A mod can also read what a subagent said: `$.session.messages({ agentId })`. It can add a row that Claude reads: `$.session.append` [S2].
- The public page of the module API does not describe this event. The event was found only in the type declarations and in the changelog [S6]. It is an inference that its fields can change without a note in the documentation.
- The declarations shipped with the installed program [S9] agree with [S2] on this event and name more fields: `handle` on each message, `toolUses` and `toolResults`, and `tokensBefore`, `tokensAfter` and `usage` on the result.
- A hook that fails is absent when its registration has no `.catch`: `on(...)` returns a registration that takes one [S9]. What the engine does next was not tested.

### 3. What Claude Code loads again by itself (documented)

After a compaction, Claude Code reads again from disk the instruction file of the project root, the rules without a path filter, auto memory, the description of each skill and the plan of plan mode. It makes a new Git status. Of the files that were read or edited, it keeps "the paths of up to five of the most recently modified files", since 2.1.345. Background work goes on. "Context that hooks added earlier is only summarized" [S7].

So the summary is the only copy of the first request, of the later messages of the user, and of any text that a hook added before.

### 4. The guard of Team and Enterprise logins (tested earlier here)

On a Team login, a hook of a mod on a `classic.*` event did not run, because a built-in plugin skipped it. A hook on `tool.call`, which is not a classic event, ran. The test is in [built-in mechanisms](claude-code-mechanisms.md). `session.compact` is not a classic event. Whether the guard lets it run was not tested.

### 5. Other agents

Only Codex CLI documents events of the same kind. The details are in [compaction and portability](compaction-portability.md).

## What this means for the method

The method says: after a compaction, read the run brief and the state file again. Today this is only a written rule, and a summary drops many written rules (see [restoring state after a compaction](compaction-restore.md)). The findings above give three ways to turn the rule into a mechanism:

| Way | Event | What the script does | Limits |
|---|---|---|---|
| Show the state file | `SessionStart` with `compact` | Prints the state file of the open run | The file is fresh only if the agent updated it. It helps a worker little |
| Guide the summary | `PreCompact` | Writes instructions for the summary | A model still writes the summary. Nothing was measured |
| Keep words whole | `session.compact` | Reads the transcript and puts messages back after the summary, word for word | The public page of the module API does not describe the event. What the text gives to the model is not measured |

Only the third way works in the same form for the main conversation and for each subagent, and without a file that the agent must maintain. The mechanism was [tested](#tested); the gain for the model was not measured.

## Disagreements and limits

- The note [state and recovery](state-and-recovery.md) says that the changelog "implies" that `SessionStart` runs when a subagent compacts. The line of 2.1.323 says it directly [S3].
- No page measures whether text that a hook adds improves the work. That evidence is in [compaction and restoring state](compaction-restore.md).
- The type declarations of [S2] are on the `main` branch, so they can differ from an installed version. The declarations of [S9] are the ones of 2.1.358.
- The public documentation describes the module API only in part, and the rest comes from source code.

## To test ourselves

1. With `trigger: "precompute"`, whether the hook runs once or again at the real compaction. No such event came in 14 automatic compactions ([tested](#tested)).
2. What a mod does on a version that does not know the event. The package names 2.1.275 as its minimum.
3. On a Team login, whether a hook on `session.compact` runs.
4. What the added text gives to the model, against the summary alone.

## Tested

Tested on 2026-12-29 with version 2.1.358, on Windows, in headless runs (`claude -p`) with the window of compaction set to 100,000 tokens (`--autocompact 100000`). The login was neither Team nor Enterprise. A temporary plugin, loaded with `--plugin-dir` for the session only, held one hook on `session.compact`. The hook wrote what it received and what the harness answered, and it added messages after the summary. Each run read files of plain text until the context was full. The hook had a defect in the first run: it added one empty line to its copy at each compaction. The output stream of the runs was not kept; the transcripts of the sessions were.

### The main conversation

- The event ran at every automatic compaction: 10 times in one run. `trigger` was `auto` each time, and `agentId` and `instructions` were absent.
- `messages` was the whole transcript, 12 to 27 messages, each with a `handle`. The first message of the first transcript held the opening prompt character for character, with nothing added.
- The harness returned one to four messages: the summary, as a message of the user; once a line of text of the assistant; and, in 9 of 10 compactions, the last call of a tool with its result, and once also the last line announced, `READ 3`. It never kept the opening message. The summary was 8,872 to 15,464 characters over the 10 compactions.
- The compaction began between 66,495 and 72,157 tokens, and ended between 8,586 and 26,474.
- A message built from `role` and `text` alone became part of the conversation: at the next compaction it was in `messages`, with a `handle` of its own.
- The harness did not keep that message at the following compaction. So a hook has to add the text again at every compaction, and drop the copy that the conversation holds, if it wants the text once. In the test, each transcript after the first held one copy.
- The run went on after each compaction; the run summary records a right final answer, which the raw files do not hold. The summary also held the facts that were asked for, so the test does not show what the added message gave to the model.
- With `--output-format stream-json`, the output held one `system/compact_boundary` row for each compaction. `--include-hook-events` held no row for the event.

### A subagent

- The subagent had `autoCompactWindow: 100000`, which is the smallest value allowed [S9]. Its event ran four times in one run, with the same `agentId` each time and `trigger` `auto`. The main conversation had no compaction, and no event.
- The first message of the transcript was the brief of the subagent, character for character.
- The compaction began between 77,499 and 80,524 tokens. The harness returned four or five messages: the summary, the last line of text of the assistant, and the last call of a tool with its result.
- The hook added one message of the user and one of the assistant, both built from their text alone. Both became part of the conversation and came back once. Under its first line, the message of the user was equal to the brief.
- The subagent went on after each compaction and read every file; the run summary records a right answer, passed on by the main conversation, which the raw files do not hold.

Not tested: `trigger` `precompute`, `manual` and `plugin`, a fork, a version other than 2.1.358, and a Team or Enterprise login.

### The built defence, 2026-12-30

Tested on 2026-12-30 with version 2.1.358, on Windows, in headless runs (`claude -p`). The built package of the defence was loaded with `--plugin-dir`, from a copy outside the project.

- The engine refuses a row of a hook's answer whose `toolUses` is not a list; the reason of the refusal is readable at `next.error` in the handler of the `.catch`. The built defence carries an empty `toolUses` list on every message that it builds.
- At the compactions of the main conversation, the three messages of the defence came back once each, and the part about the run was equal to the state file and the run brief of the project. At the compaction of a subagent, the two messages came back. A hook that threw after `next(e)` gave one summary, once, and the session went on, with no message of the defence in the transcript.
- The note of the context alarm reached the transcript as an attachment of the type `plugin_note`, wrapped by the harness in the text the model sees with "Note from the plan-run plugin, not from the user:", not as a row of its own.
- Loading: a plugin copy under the project's `.claude/skills` was suppressed while the project was untrusted, and its hooks never ran; `--plugin-dir` from a folder outside the project loaded the package, and its hooks answered; the option `compaction_defence` reached the hook from `--settings` in the same untrusted project.
- The trial of the case `compaction-defence` ran with the defence off and on. With the defence on, the three marks came back once each after each of five compactions, the part about the run was equal to the files, and the answer to the last message held the three rules of the first message. With the defence off, four compactions happened, no mark reached the transcript, and the model started the first request again.
- The proof and the trial ran again later that day, on the build after the repairs of the review, and the verdicts come from those runs. The proof passed in the main conversation (two compactions, the three marks once each after each, the part about the run equal to the files of the case, exactly one summary after each compaction, every mark sitting after a compaction, and the session went on), in a subagent (one compaction in the transcript of the subagent, the two marks and the opening there, the part about the run absent, and no compaction and no mark in the main conversation of the same session), and with a hook that threw after `next(e)` (two compactions, no mark anywhere, one summary after each, and the session went on). The context alarm answered its own event in the sessions of the main conversation and of the throw. The trial passed with the defence off and on: with the defence on, two compactions, the three marks once each after each, the range of the second words message began with the range of the first, the part about the run was equal to the files, and the last answer held the three rules of the first message; with the defence off, five compactions, no mark in any transcript that the session could reach, and the model read the filler notes 21 times after the first message, against 16 with the defence on. The first attempt of the defence-on command ended early at the limit of turns of the kit; the three marks had come back once each at its two compactions, so the defence did not fail.
- The kept files of the field test of 2026-12-29 answer what its probe handed up: its two rows were built as `{ role, text, toolUses: [] }`, each with the empty `toolUses` list, and the copies of those rows that came back at the later compactions carry a `handle` of their own. The sentence of 2026-12-29 above, "A message built from `role` and `text` alone became part of the conversation", named two of the three keys; the empty list was the third, and the refusal that the diagnosis of 2026-12-30 saw was the refusal of a row without it.

## Sources

| ID | Source | Date or version | How it was read | Who wrote it |
|---|---|---|---|---|
| S1 | [Hooks reference](https://code.claude.com/docs/en/hooks) | Read on 2026-12-29 | Raw text, in three parts, each extracted by a model. The passages on the cap of 10,000 characters and on the two compaction events were read here | Anthropic |
| S2 | [Type declarations of the mods](https://raw.githubusercontent.com/anthropics/claude-code/main/mods/types/claude-code.d.ts) | Branch `main` | Raw text. The sections on `session.compact` and on `$.session` were read here in full | Anthropic, source file |
| S3 | [Changelog](https://code.claude.com/docs/en/changelog) | Up to 2.1.358 | Raw text. The lines on compaction and hooks were searched and read here | Anthropic |
| S4 | [Sub-agents](https://code.claude.com/docs/en/sub-agents) | Read on 2026-12-29 | Raw text, extracted by a model. Not read again here | Anthropic |
| S5 | [Run Claude Code programmatically](https://code.claude.com/docs/en/headless) | Read on 2026-12-29 | Raw text, extracted by a model. Not read again here | Anthropic |
| S6 | [Use the mods API](https://code.claude.com/docs/en/plugins/mods/api) | Read on 2026-12-29 | Raw text, searched here for "compact": no match | Anthropic |
| S7 | [Context window](https://code.claude.com/docs/en/context-window) | Read on 2026-12-29 | Raw text, extracted by a model. The table of what survives a compaction was read here | Anthropic |
| S8 | [Hooks guide](https://code.claude.com/docs/en/hooks-guide) | Read on 2026-12-29 | Raw text. The section on putting context back after a compaction was read here | Anthropic |
| S9 | Type declarations shipped with the installed program, in the folder of its skill `plugin-authoring` | 2.1.358 | Raw text. The passages on `session.compact` and on the registration of a hook were read here; the rest came through the report of an agent | Anthropic, source file |

## Not verified

- Whether `session.compact` runs on a Team or Enterprise login, and on which version it appeared.
- The behaviour of `trigger: "precompute"` for a hook.
- `parent_session_id` as a field of a hook: it was found in no source.
- The exact rows of `DISABLE_COMPACT` and `DISABLE_AUTO_COMPACT`.
- A mechanism named "microcompaction": no page was found. The changelog says only that saved tool results are no longer added again after a compaction (2.1.333).
- The complete list of the events of a mod: the type declarations have 26,089 lines, and only part was read.
