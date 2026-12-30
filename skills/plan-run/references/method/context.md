# Context: continue, compact or restart

An agent reads its whole context again for every request. A larger context costs more, and long contexts can lower quality. The size of that effect depends on the model and the task.

## The rule

**End a context at a finished, verified unit,** after the commit and the state update. The next unit starts from the files.

A token number is only an alarm. No study supports one fixed limit for a coordinator, a worker or a reviewer. Choose an alarm level, note it in the run brief, and adjust it with your own [measures](measuring.md). When it rings, finish the current unit and start no new one. Do not stop in the middle of an unverified change.

**Write the alarm level in tokens, not as a percentage.** Half of a window of 200,000 tokens and half of a window of one million are very different amounts of text to read at each request.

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

**Going back** is a smaller step, if your harness offers it. It removes the last part of the conversation, for example a wrong path in the middle of a unit. The early part stays as it was. It may not undo changes in files, so bring the files back with Git, and note what failed.

These options are for a planned end. After a crash or a stop in the middle of a unit, other rules apply: see [restart or resume](state-and-recovery.md#restart-or-resume-the-old-conversation).

The price also depends on the **prompt cache**, which makes repeated reading cheap for a limited time. After a long pause the cache has expired, and continuing costs much more. So write the state **before** a pause, not after it. A worked example with prices is in the [research note](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/context-boundary.md).

## A good hand-over

A hand-over should be a pointer, not a story. If it must summarise hours of conversation, the state was not on disk.

1. Update the state file after each unit, not at the end of the day.
2. Write down what the code cannot say: decisions and reasons, rejected options, failed attempts, open doubts, the exact check command.
3. Mark an open question as open.
4. At the start of the next session, treat the notes as claims. Run the check again before you build on them.

### The restart test

Before you depend on a hand-over, try one. Start a new session, let it read only the plan, the run brief and the state file, and ask: "What is done, what is next, which decisions are open, and which rules hold?" If an answer is wrong or missing, the files are not complete. Correct the files, not the conversation.

## Protect the rules

A summary keeps the task but drops many rules, such as "do not touch this file". Put lasting rules in the instruction file that the harness loads again, and the rules of one run in the run brief. Give an unbreakable limit to a permission rule or a script, not to a sentence.

## Different roles

- **Worker:** ends with its unit.
- **Reviewer:** gets the request, the diff and the right to run checks. More material does not make a better review.
- **Coordinator:** keeps only the plan, short reports and decisions. It has the longest life, so protect it from detailed work.

## Compaction and hand-over are different

Both make room in a full context, and both can happen without you. They do not give the same result:

| | Compaction | Hand-over |
|---|---|---|
| What happens | The harness replaces the conversation with a summary, and the same session goes on | The session ends, and a new one starts from the files |
| What survives | What the summary keeps. The task usually, many rules not | What is on disk |
| When | When the context is full, even in the middle of a unit | At the end of a unit |
| Automatic form | Usually built into the harness | Needs an extra part, see below |

So automatic compaction is a **safety net**, not a hand-over. Keep it on, and try not to need it.

**Losses can add up.** In a harness that puts nothing back, a second compaction works on a conversation that already begins with a summary, so a detail that is lost once does not return. A harness can put the words of the conversation back after a compaction. The page of your harness says whether yours does: see [hand-over](../harnesses/claude-code.md#hand-over). Files keep the work, but they do not repair a tired context: only a planned end does. This is a judgement: no study of repeated compaction in long coding work was found.

After a compaction, read the run brief and the state file again before you go on. Do not trust the summary for rules, decisions and numbers.

## Automatic hand-over

A hand-over has three steps: notice that it is time, save the state, start again. Each step can be done by you or by a mechanism. There are four levels:

| Level | Who notices | Who saves | Who starts again | Fits |
|---|---|---|---|---|
| **Manual** | You | The agent, when you ask | You | Work with you nearby |
| **With an alarm** | A program that reads the size of the context | The agent, when the alarm tells it | You | Long interactive sessions |
| **By structure** | Nobody: each session builds one unit | The agent, after each unit | A script | Exact units in sequence, also without you |
| **By threshold** | A script that reads the size | The agent | The harness or a script, by itself | Not advised as a starting point |

```mermaid
flowchart TD
    A{"Do you talk with the agent<br/>during the units?"} -- yes --> B{"Do sessions often become<br/>longer than you want?"}
    B -- no --> M["Manual"]
    B -- yes --> L["With an alarm"]
    A -- no --> S["By structure:<br/>one session per unit"]
```

**By structure is the best automatic form.** It needs no measure of the context, because a new session starts after every unit anyway. The [script chain](patterns.md#script-chain) works like this.

**The alarm is for interactive sessions.** It does not end anything. It says: finish this unit, save the state, start nothing new. A person then starts the next session. An alarm in the middle of a unit must not stop the unit.

**A full restart by threshold** is attractive, but it adds parts that can fail: it must not cut a unit in two, lose a message or restart forever. It also saves little if the state is already on disk: one short message from you, and the cost of one request on a long context if the prompt cache has expired. It does not repair a missing state. No comparison with the end of a unit was found, so it stays a [hypothesis](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/roadmap.md#hypotheses-to-test).

### Hand-over notes and the state file

Some harnesses and skills can write a summary of the conversation for the next session. It is useful, but it is not a second state file:

| Situation | Use |
|---|---|
| A run with a plan | The state file. The message to the next session only points to it |
| Work without a plan, such as research or an open discussion | A hand-over note. There is no other home for the state |
| A run, plus something that has no home yet | First put each fact in [its home](state-and-recovery.md#one-home-for-each-fact). Then no note is needed |

Keep a note that must survive in a folder that is not cleaned automatically. A note in a temporary folder is not in Git, so it does not reach another computer or [the other system](several-systems.md) either.

### Should a mechanism block the end?

A harness may let a script refuse the end of a turn until the state is saved. Do not start with this. It adds a loop that needs its own limit, and it can prove that the state file changed, but not that it is complete. An update after each unit makes it unnecessary, and in a script chain the script already stops at uncommitted changes. Consider it only if sessions with an alarm still end without a saved state.

### Which level hands over

With several agents, not every context needs a hand-over. The rule: **only a context that lives longer than one unit or group hands over, and each one saves only what it owns.**

| Context | Hand-over | What must be on disk |
|---|---|---|
| Single session | Yes, at a verified unit | State file |
| Worker | No. It ends with its unit | Unit report and commit |
| One coordinator | Yes, at a verified unit, when no worker is running | State file |
| Middle coordinator | No. It ends with its group. If it fills up earlier, the groups are too large | Reports of its workers |
| Main session above coordinators | Yes, between two groups | State file |
| Script | No. It has no context | Its log |

Do not pass a hand-over down from the main session to the layers below. An order such as "hand over now" can stop a worker in the middle of a change. Let the running group finish, then replace the top. If the state file is up to date, the new session needs only a pointer to it, so a long text written by a full context is not necessary.

### In your harness

What your harness offers for each level is on its [page](../harnesses/README.md). For Claude Code, see [hand-over](../harnesses/claude-code.md#hand-over).

## Evidence

[Context boundary](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/context-boundary.md), [continuation](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/continuation.md), [state and recovery](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/state-and-recovery.md). The table of levels is a judgement.
