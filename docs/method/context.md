# Context: continue, compact or restart

An agent reads its whole context again for every request. A larger context costs more, and long contexts can lower quality. The size of that effect depends on the model and the task.

## The rule

**End a context at a finished, verified unit,** after the commit and the state update. The next unit starts from the files.

A token number is only an alarm. No study supports one fixed limit for a coordinator, a worker or a reviewer. Choose an alarm level, note it in the run brief, and adjust it with your own [measures](measuring.md). When it rings, finish the current unit and start no new one. Do not stop in the middle of an unverified change.

## Three options

| Option | Choose it when | Price |
|---|---|---|
| **Continue** | The next unit uses the same files and reasoning, little work remains, and the pause is short | The whole context is read at each request |
| **Restart** from files | The unit is done, the subject changes, the path was wrong, or a long pause is coming | The new session must read the project again |
| **Compact** | You are in the middle of a unit and cannot stop cleanly | Details are lost, mostly rules and limits |

```mermaid
flowchart TD
    A{"Is the current unit<br/>finished and verified?"} -- no --> W{"Was the path<br/>wrong?"}
    W -- yes --> X["Note what failed, then restart<br/>from the last verified commit"]
    W -- no --> B{"Is there room<br/>to finish it?"}
    B -- yes --> C["Continue to the end of the unit"]
    B -- no --> D["Write down decisions and attempts,<br/>then compact"]
    A -- yes --> E["Commit and update<br/>the state file"]
    E --> F{"Same files, little work left,<br/>and no long pause?"}
    F -- yes --> G["Continue"]
    F -- no --> H["Restart from the files"]
```

These options are for a planned end. After a crash or a stop in the middle of a unit, other rules apply: see [restart or resume](state-and-recovery.md#restart-or-resume-the-old-conversation).

The price also depends on the **prompt cache**, which makes repeated reading cheap for a limited time. After a long pause the cache has expired, and continuing costs much more. So write the state **before** a pause, not after it. A worked example with prices is in the [research note](../research/context-boundary.md).

## Make a restart cheap

A hand-over should be a pointer, not a story. If it must summarise hours of conversation, the state was not on disk.

1. Update the state file after each unit, not at the end of the day.
2. Write down what the code cannot say: decisions and reasons, rejected options, failed attempts, open doubts, the exact check command.
3. Mark an open question as open.
4. At the start of the next session, treat the notes as claims. Run the check again before you build on them.

## Protect the rules

A summary keeps the task but drops many rules, such as "do not touch this file". Put lasting rules in the instruction file that the harness loads again, and the rules of one run in the run brief. Give an unbreakable limit to a permission rule or a script, not to a sentence.

## Different roles

- **Worker:** ends with its unit.
- **Reviewer:** gets the request, the diff and the right to run checks. More material does not make a better review.
- **Coordinator:** keeps only the plan, short reports and decisions. It has the longest life, so protect it from detailed work.

## Automatic hand-over

The idea is attractive: the agent notices a full context, writes its state and starts again. It saves little if the state is already on disk, and it does not repair a missing one. A structural end, such as one session per unit, is simpler and has fewer parts. This is a judgement: no direct comparison was found. If you want an automatic guard, see what your [harness](../harnesses/README.md) allows.

## Evidence

[Context boundary](../research/context-boundary.md), [continuation](../research/continuation.md).
