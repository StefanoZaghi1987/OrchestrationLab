# Verification

Checks are where quality is won. An error that is found after a unit costs one repair. An error that stays in the code makes later units fail too.

## Four levels

| Level | What | When |
|---|---|---|
| 1. Script | Tests, types, linter, build, run by a script that records command, exit code and output | After **every** unit |
| 2. Behaviour | At least one test that failed before the change and passes after it, compared with the plan | Before another unit builds on this one |
| 3. Independent review | One reviewer with a fresh context | By risk: see below |
| 4. Final review | The whole change: one reviewer with a fresh context if the run brief asks for it, then the decision of a person | At the end of the run |

**Run the full check once for each unit, as the last step before "done".** During the unit, before a review and after a repair, the check of the unit is enough. If the full check fails, repair and run it again. If it stays slow after [a split](#when-the-check-is-slow), the run brief may place it after a small group of units, and at the end of the run. An error can then reach the other units of the group.

The agent's own passing tests are weak proof, because an agent often tests what it wrote and not what was asked. Where you can, write the acceptance check before the run.

## When to add an independent review

Review **the unit** when at least one of these is true:

- a later unit uses its code or data. To come later in the order is not enough;
- it touches security, data, money or a public interface;
- a mistake would be hard to undo;
- the plan was unclear, or the agent had to make a decision.

Independent units with low risk need no review of their own. A change that is mechanical and fully covered by tests may need only levels 1 and 4.

## When to ask for a final review

A review of one unit does not see errors **between** units. Ask for one fresh reviewer of the whole change when at least one of these is true:

- units that were built in different contexts use each other's code or data;
- a mistake in the whole would be serious or hard to undo.

A small plan with low risk, built in one context, does not need it: the person reads the change. Write the choice and its reason in the run brief. The debrief starts this review when every unit is proved, and records its commit. Its proven errors become new units, and a later final review reads only what changed since then. A merge that joins the commits changes no code, so the record stays valid. This rule is a judgement.

## The reviewer

- **Fresh context.** Give it the request, the diff and the right to run checks. Do not give it the author's whole history.
- **No writing.** It reports. The author repairs, or a fresh worker that receives the findings if the author has ended.
- **Not weaker than the author.** A weak reviewer can make good code worse. A different model of similar strength can find different errors.
- **Proof for each finding:** a failing command, or a file and line with a concrete case.

**What to write for the reviewer:** the request and the rules that hold for the unit, the diff or the commits, the check command, what it must not change, and the form of a finding: place, concrete case, proof, consequence. Tell it that the report of the author is a claim to test, and that a good reason for a choice does not make an error smaller. In a second review, ask for one answer for each earlier finding: repaired, or not repaired.

**A true finding that can wait** also needs a place. Proven errors are repaired now. A finding that is true but no error, for example a slow query or a name that misleads, goes into the state file under "Minor findings", and the work goes on. The final review and the debrief read this list, and the user decides. Without it, the finding is lost with the context.

Treat a review as a list of findings to prove, not as a pass or a fail. Models often accept wrong code and reject correct code. The author may refuse a finding and give a reason.

## When to stop

1. One review, one repair with all accepted findings, then run the check of the unit again. A repair is a new commit. If the project wants one commit for each unit, the repair may amend it, but only in the session that made it, if it is the last commit, not pushed, and no report or second review needs it. A worker never amends.
2. A second round only for a failure that can be reproduced, or after a large repair. Review what changed and the parts that refer to it.
3. Stop when a round finds no proven defect.
4. After two failed repairs of the same problem, stop. Change the approach or ask the user.

```mermaid
flowchart TD
    A["The check of<br/>the unit passes"] --> B{"Review asked for<br/>this unit?"}
    B -- no --> F["Full check, once"]
    F -- passes --> Z["Unit is verified"]
    F -- fails --> E
    B -- yes --> C["One independent review"]
    C --> D{"Proven errors?"}
    D -- no --> F
    D -- yes --> E["One repair with all proven<br/>errors, then the check of the unit"]
    E -- "failed twice" --> S["Stop: new approach,<br/>or ask the user"]
    E -- "check passes" --> G{"Large repair, or a failure<br/>that can be reproduced?"}
    G -- no --> F
    G -- yes --> H["Second review: changes, and<br/>the parts that refer to them"]
    H --> D
```

For more coverage, use two reviewers at the same time and one combined repair, instead of more rounds. Keep the last version that passed its checks.

## When the check is slow

- Split it into parts that do not depend on each other, and run them at the same time. The number of tests must be the same as in the unsplit check.
- Keep the order of the tests inside a file. If a part fails, run it again unsplit before you judge the code. If it passes then, correct the split.
- If one system is much faster, build the unit there, and run the check in the run brief before you mark it done. See [several systems](several-systems.md).

This advice comes from one job and is a judgement.

## Protect the checks

- Report every change to an existing test. The user sees it in the debrief.
- Give the agent an honest way out: it may say that a test or the plan is wrong, and stop.
- A step that was not run is reported as not run.

## Using skills that review every unit

Some skills for subagent work review each task and allow many repair rounds. Before you use one, compare its rule with the depth chosen in the run brief. If they differ, tell the agent which rule wins for this run.

## Evidence

[Verification](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/verification.md). No direct comparison was found between a review per unit and one review per run. The choice by risk is a judgement.
