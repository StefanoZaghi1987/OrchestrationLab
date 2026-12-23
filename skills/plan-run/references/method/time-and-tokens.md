# Saving time and tokens

Quality comes first. This page lists what makes a run faster or cheaper **without** giving it up. The order is a judgement: first the steps with little risk for quality, then those that need care.

## Where time and tokens go

```mermaid
flowchart TD
    A["Cost of a run"] --> B["Reading the context<br/>again at each request"]
    A --> C["Work that is thrown away<br/>wrong units, repairs"]
    A --> D["Starting each agent<br/>reading the project"]
    A --> E["Reviews and<br/>repeated reviews"]
    F["Time of a run"] --> C
    F --> D
    F --> E
    F --> G["Waiting for a person<br/>or for slow checks"]
```

Repairs, new starts and reviews cost both time and tokens. Begin there.

## Low risk: do these first

| Do this | Saves | Why it works | More |
|---|---|---|---|
| Settle open questions before the run | Both | A wrong assumption costs a whole unit. In one study, asking first raised results and lowered cost | [Decisions and questions](decisions-and-questions.md) |
| Run a check after every unit | Both | An error found late has already harmed other units | [Verification](verification.md) |
| End the context at a verified unit | Tokens | The next unit does not read the old conversation at each request | [Context](context.md) |
| Write the state before a pause | Both | After a pause the prompt cache has expired, and a long context is processed again at full price | [Context](context.md) |
| Keep short, exact notes for the next session | Both | In one study, notes cut the text read by the next agent by 42 to 63%, compared with the code alone | [State and recovery](state-and-recovery.md) |
| Let scripts do repeated steps | Both | A script gives the same result each time, and its work needs no model | |
| Run fast checks during a unit and the full suite at its end | Time | The agent waits less | [Verification](verification.md) |
| Let independent units continue when one is blocked | Time | One question does not stop the whole run | [Decisions and questions](decisions-and-questions.md) |

## Some risk: choose them on purpose

| Do this | Saves | Risk for quality | Safe limit |
|---|---|---|---|
| Review by risk, not every unit | Both | An error in a unit without review is found later | Keep the review where [the rules](verification.md#when-to-add-an-independent-review) ask for it |
| In a second review, read only the changes and what refers to them | Both | An older error stays hidden | Do a full final review |
| Stop the review of a plan after one round | Both | A gap appears during the run | Review again if a decision, an interface or a dependency changed: [plan readiness](plan-readiness.md#when-to-review-again) |
| Put similar small units into one context | Tokens | The context grows, and one error can touch more work | Keep a check and a commit for each unit |
| Use a cheaper model to explore | Tokens | It can miss a file. The run can also become slower | Do not use it for the coordinator or as the only reviewer: [models](models.md) |
| Prepare the plan of the next milestone while this one is built, in its own worktree | Time | The plan describes code that is not finished | Write only the plan. Check it against the finished code before you approve it |
| Use parallel writers | Time | Conflicts, repairs, more review. Costs **more** tokens | Only when [all the conditions](parallel-work.md#conditions-for-parallel-writers) hold |

## What does not save

- **More agents by default.** Each one reads the project again. In the largest comparison found, the average run became slower.
- **A cheap model that needs many repairs.** Count the cost of a verified unit, not the price of a token.
- **Very small units.** Each new session must read the project first. Also, in one small pilot, giving one task in several steps about doubled the cost, with no stable change in success.
- **Fewer tokens as the only target.** Reading from the cache is cheap and writing is not. In one test, a tool that made command output 38% shorter raised the bill by about 7%.
- **Skipping the check.** It moves the cost to a later unit, where it is higher.

## If the budget becomes short during a run

1. Finish the current unit, with its check and commit. Start no new one.
2. Update the state file, with the exact next step.
3. Decide with the user: continue later, or build fewer units. Do not lower the depth of verification to finish the list.

## See if it worked

Change one thing at a time, and compare the **cost per verified unit** and your own minutes: [measuring](measuring.md). Two identical runs can differ by a factor of two, so one good run is not proof.

## Evidence

[Context boundary](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/context-boundary.md), [measuring runs](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/measuring-runs.md), [parallel work](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/parallel-work.md), [reviewing specifications and plans](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/reviewing-specs-and-plans.md), [verification](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/verification.md), [model choice](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/model-choice-and-gateways.md). No study compares these steps with each other, so their order and the safe limits are a judgement.
