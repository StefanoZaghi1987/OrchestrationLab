# A complete example

This page follows one run from the approved plan to the final report. **The project, the numbers and the results are invented.** They show how the method is used, not how well it works.

New words are in the [glossary](../GLOSSARY.md). The ideas behind them are in [concepts](concepts.md).

## The job

A web application manages the loans of a small library. The user wants it to send an email two days before a book is due. The specification and the plan are approved.

| Unit | Depends on | Check |
|---|---|---|
| 1. Rules: who gets a reminder, and when | none | `pytest tests/test_rules.py` |
| 2. Table of sent reminders and user preferences | none | `pytest tests/test_storage.py` |
| 3. Text of the email | 1 | `pytest tests/test_email.py` |
| 4. Daily job that sends the reminders | 1, 2, 3 | `pytest tests/test_job.py` |
| 5. Page where a reader turns reminders off | 2 | `pytest tests/test_preferences.py` |
| 6. Test of the whole path, and documentation | 4, 5 | `pytest` |

```mermaid
flowchart LR
    U1["1 Rules"] --> U3["3 Email text"]
    U1 --> U4["4 Daily job"]
    U2["2 Storage"] --> U4
    U3 --> U4
    U2 --> U5["5 Preferences"]
    U4 --> U6["6 Whole path"]
    U5 --> U6
```

## 1. Preflight

The user asks the agent:

```text
Read docs/method/choosing.md in ../OrchestrationLab.
Help me choose how to run the plan in docs/plans/reminders.md.
Show me two or three alternatives, and wait for my choice.
```

The agent reads the plan and the code, and collects the facts:

| Fact | Value | Source |
|---|---|---|
| Plan ready | Yes, with one open question | Plan |
| Units | Six. The longest chain has four: 1, 3, 4, 6 | Plan |
| Checks | One for each unit. The full suite takes three minutes | Tests |
| Damage of a mistake | Readers could get wrong or repeated emails | Plan |
| Presence | The user is nearby this afternoon | User |
| Earlier measures | None | Project |

It then asks its open question:

> **What happens when a book is due on a day when the library is closed?** The plan does not say.
>
> - **Count from the due date anyway (recommended).** Simple, and the due date on the page stays true.
> - Count from the next open day. Kinder to the reader, but it needs a calendar of closed days.

The user chooses the first option.

## 2. Alternatives

> **Recommended: `session-chain`, one session for each unit, you nearby.** The agent must read a large part of the application, so six units may not fit in one context. The units follow each other, and each has a check. Time and tokens: no data for this project. Tokens are probably lower than in one long session. Main risk: a decision that is missing from the files, so each session ends with the state file.
>
> **Alternative: `single-session`.** Simpler to start and to follow. Main risk: the conversation is compacted before unit 6, and the rule "never send a real email" may disappear from the summary.
>
> **Not advised: parallel writers.** Six units divided by a chain of four is 1.5, so the best possible gain is small.

The user agrees with the first one.

## 3. Run brief

The agent fills in the [template](../templates/run-brief.md). The most important parts:

- **Run shape:** `session-chain`. **Chosen by:** user. **Next unit started by:** the user.
- **Presence:** attended.
- **May change:** `reminders/`, `pages/preferences.py`, `tests/`, `docs/`, one new migration.
- **Must not change:** the loan rules and the existing tests.
- **Never without the user:** send a real email, run the migration on real data, push.
- **Review:** independent for unit 4, because it sends messages to people. Later units use the code of units 1, 2 and 3, so the rule asks for a review there too. The user accepts an exception, and the run brief says why: they are small, easy to undo and fully covered by their checks. They get a script check and the final review.
- **Final review:** yes, by a fresh agent, because units from different sessions use each other's code.
- **Limits:** two repair attempts for the same problem, at most two added units.

"Never send a real email" is also a technical limit: the test settings have no address of a mail server.

## 4. The run

Each session starts in the same way: read the plan, the run brief, the state file and the recent commits, run the last check again, then build the next ready unit.

**Units 1, 2 and 3** pass their checks at the first attempt.

**Unit 4 fails, and is repaired.** The check starts the job twice, as after a crash, and finds two emails for the same loan. The agent now saves the reminder before it sends the email. The check passes, and the unit is committed.

The independent reviewer gets the request, the change and the right to run tests. It finds one error and proves it with a failing test: if sending fails, the reminder is marked as sent and never tried again. The agent adds a state "to be sent". The scripts pass. This was a small repair and the failure no longer appears, so there is no second review.

**A decision is recorded.** The plan does not say at what time the job runs. Several answers are reasonable, and a change is easy. The agent chooses 8:00 and writes the decision down.

**Unit 5 stops with a question.** The page turns reminders off. Should it also turn off the messages about books that are already late? This changes what a reader receives, so it is not a choice for the agent. It marks the unit as blocked. Unit 6 depends on it, so nothing else is ready, and the session ends.

At that moment, the [state file](../templates/state.md) contains:

> **Last verified commit:** `4d1e` · **Next step:** answer question 1, then start unit 5
>
> | Unit | State | Check result, commit, and review if asked |
> |---|---|---|
> | 1. Rules | done | `pytest tests/test_rules.py`, 9 passed, `a13c` |
> | 2. Storage | done | `pytest tests/test_storage.py`, 6 passed, `b7f0` |
> | 3. Email text | done | `pytest tests/test_email.py`, 5 passed, `c922` |
> | 4. Daily job | done | `pytest tests/test_job.py`, 8 passed, review done, `4d1e` |
> | 5. Preferences | blocked | Question 1 |
> | 6. Whole path | not started | |

The next session begins by showing the open question. The user answers: "No, late messages always arrive." Units 5 and 6 are built and pass.

## 5. Debrief

Every unit is proved, so the debrief starts the final review. A fresh agent reads the whole change and changes nothing. It finds no proven error, and the state file records the commit that it read.

The user gets the [debrief](../templates/debrief.md). In short:

> **In short:** readers get one reminder two days before the due date, and can turn it off. Nothing was tested with a real mail server.
>
> **Units:** 6 planned, 6 verified. The full suite passes on the last commit. Final review: done, no proven error.
>
> **Decision to confirm:** the job runs at 8:00. If you change it, edit one setting.
>
> **Not checked:** real sending, and the migration on a copy of the real data.
>
> **Measures:** 3 hours 10 minutes from start to verified. Your time: about 25 minutes. Tokens: 21 million, mostly read from the cache (`measure_runs.py`). Repairs: 2.
>
> **Next step:** you review the change, then try the migration on a copy of the data.

The user confirms 8:00 and reads the change. The run is finished, but the work is approved only after this reading by a person.

## The same plan during a night

This is invented too. The user wants to leave after unit 4, and asks: "Can units 5 and 6 run tonight?"

1. **The preflight says what is missing.** Every unit has a check. The boundary and the short attended trial are missing.
2. **The user prepares them in the afternoon.** The run gets a container without a mail server and without a Git login. The agent tries exactly this setup on a disposable clone, with one tiny unit, while the user watches. Unit 4, the one with the highest risk, is also built and reviewed before the user leaves.
3. **The question about late messages is asked before the user leaves.** During the night, nobody could answer it, and both units would wait.
4. **The user agrees to the start of the script.** Limits: two sessions, three hours, a budget for each session.

```mermaid
sequenceDiagram
    participant U as User
    participant S as Script in a container
    participant A as One session for each unit
    participant G as Files and Git
    U->>S: Start, with limits
    S->>A: Unit 5
    A->>G: Code, commit, state file
    S->>S: Check passes
    S->>A: Unit 6
    A->>G: Code, commit, state file
    S->>S: Check fails
    S->>G: Log: stopped after unit 6
    U->>G: Morning: debrief, runs the checks again
```

**In the morning,** the log says that the check failed after unit 6, so the script stopped. The debrief shows unit 5 as proved and unit 6 as not proved: its session wrote "done", but one old test fails. The user agrees with a repair, and it is the first work of the day. The night gave one verified unit, and no damage.

## What this example shows

- **The question before the start** was cheap. During unit 1, it would have stopped that unit and all the units that depend on it.
- **The check found the first error, and the review found another one.** Each had its own job.
- **The state file made the pause harmless.** The next session needed no story about the past.
- **The report says what was not checked,** so the user knows where to look.
- **The measures stay in the project.** The next preflight can use them instead of writing "no data".

## If the situation were different

| Change | Effect on the choice |
|---|---|
| Two small units in a few files | `single-session`, and no process beyond the check |
| A decision after almost every unit | `coordinated-workers`, with one conversation for all decisions |
| The user leaves for the night | Possible only inside a real boundary, and after [the whole checklist](method/unattended-runs.md#checklist-before-the-start). Unit 5 would wait until morning, if nobody asks its question before: see [the same plan during a night](#the-same-plan-during-a-night) |
| Eight large, independent units after unit 1 | Parallel writers become worth a look: see [the conditions](method/parallel-work.md#conditions-for-parallel-writers) |
