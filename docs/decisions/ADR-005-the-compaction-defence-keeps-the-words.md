# ADR-005: The compaction defence keeps the words of the conversation

## Status

Accepted

## Date

2026-12-29

## Context

The method says that after a compaction the agent reads the run brief and the state file again. That rule is only written, and a summary drops written rules: in 44 real sessions a summary dropped 19% of the constraints, and more than a third of the process instructions and of the excluded scope ([restoring state after a compaction](../research/compaction-restore.md)).

A compaction in a run of `plan-run` takes away the words that steer the work: the message that opened the conversation, which for a subagent is its brief, and the later messages of the user. The harness never keeps the opening message, and the summary becomes the only copy of the words ([compaction hooks](../research/compaction-hooks.md)).

Claude Code offers a mod the event `session.compact`. It runs before and after a compaction, in the main conversation and when a subagent compacts its own conversation, and a hook can add messages after the summary. A field test on 2026-12-29 confirmed this in both cases ([what was tested](../research/compaction-hooks.md#tested)).

## Decision

**The compaction defence keeps the words of the conversation and adds no second note.**

A mod of the package `plan-run` reacts to the event `session.compact`. After the summary it puts back, word for word:

1. the message that opened the conversation, which for a subagent is its brief.
2. the later messages of the user, and the prose of the assistant, without the outputs of tools.
3. in the main conversation only, when exactly one run is open: the next step, the open questions and the decisions to confirm of its state file, and the scope and limits of its run brief.
4. one sentence that gives the code and the checks priority.

- Subagents are covered: the event runs also when a subagent compacts its own conversation.
- It is on by default when the package is loaded, with an option to turn it off. The part about the run says nothing when no run is open.
- All that the defence adds at one compaction stays within 10,000 characters, and the opening message comes first.
- No note joins the files of the method: the words come from the transcript, and the part about the run comes from the state file and the run brief that already exist.
- It replaces no rule of the method. The compaction stays a safety net, and the state file stays updated after each unit.

## Alternatives considered

### A `SessionStart` hook with the matcher `compact` that prints the state file

- For: the event is documented, and the guide of the vendor recommends exactly this form to put context back after a compaction. It needs no event of the module API.
- Against: the state file is fresh only if the agent updated it, and it helps a worker little: a subagent needs its unit brief, not the state of the run. It returns none of the words of the conversation.
- Rejected. It was the fallback of this work, planned only for the case that the field test failed. The field test passed.

### Instructions for the summary with `PreCompact`

- For: it runs before the compaction, so the instructions reach the model that writes the summary. It is a documented event.
- Against: a model still writes the summary, and a summary loses the hardest content: in 44 real sessions it dropped 35.9% of the process instructions and 36.8% of the excluded scope ([restoring state after a compaction](../research/compaction-restore.md)). What the instructions give to the model was not measured.
- Rejected.

### A second note that the agent writes

- For: a script can print the note after the compaction, and the agent can keep it current while it works.
- Against: it adds a second home for the state, next to the state file, and the upkeep stays with the agent. Writing the state to a file without putting it back did not beat a plain summary in one study. The tools that print such a note leave the upkeep to the agent, and none says what happens when a subagent compacts ([restoring state after a compaction](../research/compaction-restore.md)).
- Rejected.

### The written rule alone

- For: no code to build, and no event of a mod to depend on.
- Against: the rule depends on the agent, and a summary drops written rules, as the numbers above show.
- Rejected for these reasons.

## Consequences

- The defence must add its text again at every compaction. The harness does not keep the message that the hook added: at the next compaction the hook drops the copy that the transcript holds and adds one copy, so the words come back once ([what was tested](../research/compaction-hooks.md#tested)).
- The field test showed that the event ran at every automatic compaction, in the main conversation and in a subagent, and that the first message came back character for character. Every run went on and ended with the right answer.
- Limits stay: the first version reads state files in `docs/runs/*/` only, while the skill says "or where the project says". The package names 2.1.275 as its minimum version, and the event is in the changelog of 2.1.333. In which version it appeared, and what the mod does on a version without it, was not tested. Whether the event runs on a Team or Enterprise login was not tested. What the added text gives to the model was not measured.
- The defence ships in release 2.1.0 of the package `plan-run`.
