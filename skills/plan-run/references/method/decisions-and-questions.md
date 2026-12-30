# Decisions and questions

The user takes part mainly before and after a run. The aim is to ask early, ask once, and never hide a decision.

## Before the run

The preflight collects what could stop or divert the work: contradictions in the plan, missing choices, unclear limits, needed permissions. The agent asks in one group, and for each question gives:

- the context in one or two sentences, so that it can be understood alone;
- two to four options, with the effect of each;
- its recommendation, first.

It does not ask what it can find in the project, or what has an obvious default. It states the default instead.

## During the run: three levels

| Level | When | What the agent does |
|---|---|---|
| **Decide** | The choice is local, easy to undo and inside the plan. *Example: the name of a helper* | Continues |
| **Decide and record** | Several answers are reasonable, the effect is wider, but it can be undone. *Example: a date format used in several reports* | Chooses what fits the plan best, writes the decision, its reason and what would change if it is wrong, and continues |
| **Stop and ask** | The choice changes the plan, a public interface or stored data, needs new access, or cannot be undone | Stops this unit, writes the question with options, and continues only with independent units |

```mermaid
flowchart TD
    A["A choice appears"] --> B{"Changes the plan, a public interface<br/>or stored data, needs new access,<br/>or cannot be undone?"}
    B -- yes --> S["Stop this unit and ask.<br/>Continue with independent units"]
    B -- no --> C{"Several reasonable answers,<br/>with a wider effect?"}
    C -- yes --> R["Decide and record"]
    C -- no --> D["Decide"]
```

If a level is unclear, use the higher one. A user who is present can answer at once, but the question and the answer are still written down.

**Units that build on a recorded decision are provisional.** Name the decision next to the unit in the state file. If the user reverses it, the units to correct are known at once. If many units depend on one decision, it was not a small one: ask before the next unit.

**Many open questions are a signal.** If most of the units that are left wait for an answer, stop the run and ask. The plan was not ready.

**If you are available but not watching,** let the harness or the script tell you when a question appears, for example with a sound or a message. A notice is a help, not a record: the question is still written in the state file.

## Where they are written

Decisions and questions live in the [state file](../templates/state.md) of the run, or in the task tracker if the project uses one. Not in both. A decision that is hard to reverse and shapes the project becomes an ADR after the user confirms it.

A file is easy to forget. So every session that starts with the user present **begins by showing the open questions**.

## The debrief

At the end of a run, or at each planned stop, the user receives a [debrief](../templates/debrief.md). Do it before the merge: a merge can join all commits of the run in one, and then the commits of the units are no longer in the history. After such a merge, the merge commit takes their place, and the debrief says so. It contains:

1. the state of each unit: done, in progress, failed, blocked, not started. A unit marked done without a commit, a passing check or a review that the run brief asks for is shown as "not proved";
2. proof for each finished unit: check, result, commit, and the review if one was asked for. The same for the final review of the whole change;
3. decisions to confirm or reverse, with the effect of a change;
4. open questions, with options and a recommendation;
5. what was not done or not checked, and changes to existing tests;
6. time, tokens and attempts;
7. the exact next step.

The user can confirm, correct, ask for changes or add details. Corrections become units with their own checks. The debrief itself repairs nothing, also when the user agrees with a repair: first the answers are recorded and committed, then the repair is the next step of the run. It starts when the user asks for it. A unit whose check, commit or review is missing or fails goes back to "in progress". The run stays open until the user closes it, and the state file records this. It is best to reverse a recorded decision early, before more work depends on it.

## Evidence

Asking before coding has good support: in one study, it raised solved tasks from 54.8% to 70.4%, at a lower cost. In another, questions mixed with coding gave much worse results than questions asked first ([reviewing specifications and plans](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/reviewing-specs-and-plans.md)). In both, a model that knew the answers played the user.

The three levels, provisional units and the signal of many questions are a judgement. The levels follow from findings on unclear scope, prompts that nobody answers, and false reports in [unattended runs](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/unattended-runs.md) and [continuation](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/continuation.md).
