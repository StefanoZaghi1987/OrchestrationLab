# Verification

Checks are where quality is won. An error that is found after a unit costs one repair. An error that stays in the code makes later units fail too.

## Four levels

| Level | What | When |
|---|---|---|
| 1. Script | Tests, types, linter, build, run by a script that records command, exit code and output | After **every** unit |
| 2. Behaviour | At least one test that failed before the change and passes after it, compared with the plan | Before another unit builds on this one |
| 3. Independent review | One reviewer with a fresh context | By risk: see below |
| 4. Final review | The whole change, then the decision of a person | At the end of the run |

The agent's own passing tests are weak proof, because an agent often tests what it wrote and not what was asked. Where you can, write the acceptance check before the run.

## When to add an independent review

Review **the unit** when at least one of these is true:

- other units build on it;
- it touches security, data, money or a public interface;
- a mistake would be hard to undo;
- the plan was unclear, or the agent had to make a decision.

Review **once at the end** for independent units with low risk. A change that is mechanical and fully covered by tests may need only levels 1 and 4.

## The reviewer

- **Fresh context.** Give it the request, the diff and the right to run checks. Do not give it the author's whole history.
- **No writing.** It reports. The author repairs, or a fresh worker that receives the findings if the author has ended.
- **Not weaker than the author.** A weak reviewer can make good code worse. A different model of similar strength can find different errors.
- **Proof for each finding:** a failing command, or a file and line with a concrete case.

Treat a review as a list of findings to prove, not as a pass or a fail. Models often accept wrong code and reject correct code. The author may refuse a finding and give a reason.

## When to stop

1. One review, one repair with all accepted findings, then run the scripts again.
2. A second round only for a failure that can be reproduced, or after a large repair. Review what changed and the parts that refer to it.
3. Stop when a round finds no proven defect.
4. After two failed repairs of the same problem, stop. Change the approach or ask the user.

```mermaid
flowchart TD
    A["Scripts pass"] --> B{"Review asked for<br/>this unit?"}
    B -- no --> Z["Unit is verified"]
    B -- yes --> C["One independent review"]
    C --> D{"Proven errors?"}
    D -- no --> Z
    D -- yes --> E["One repair with all<br/>accepted findings"]
    E --> F{"Scripts pass?"}
    F -- "no, first or<br/>second attempt" --> E
    F -- "no, two repairs<br/>have failed" --> S["Stop: new approach,<br/>or ask the user"]
    F -- yes --> G{"Large repair, or a failure<br/>that can be reproduced?"}
    G -- no --> Z
    G -- yes --> H["Second review: changes, and<br/>the parts that refer to them"]
    H --> D
```

For more coverage, use two reviewers at the same time and one combined repair, instead of more rounds. Keep the last version that passed its checks.

## Protect the checks

- Report every change to an existing test. The user sees it in the debrief.
- Give the agent an honest way out: it may say that a test or the plan is wrong, and stop.
- A step that was not run is reported as not run.

## Using skills that review every unit

Some skills for subagent work review each task and allow many repair rounds. Before you use one, compare its rule with the depth chosen in the run brief. If they differ, tell the agent which rule wins for this run.

## Evidence

[Verification](../research/verification.md). No direct comparison was found between a review per unit and one review per run. The choice by risk is a judgement.
