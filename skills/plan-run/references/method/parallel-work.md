# Parallel work

Several agents at once do not simply divide the time. In the largest comparison found, the average run became slower and used more tokens. Where time was saved, the gain was usually between 1.2 and 2 times.

## Two kinds

| Kind | Risk | Default |
|---|---|---|
| **Read-only helpers** that search, analyse or review | Low: they change nothing. They still cost tokens | Allowed when they do not block the writer |
| **Parallel writers** that change code at the same time | High: conflicts, shared state, merges, more review | Off. The user must agree each time |

## Conditions for parallel writers

Offer them only if **all** of these are true:

1. **There is enough parallel work.** Divide the number of units by the longest chain of dependent units. The result is the best possible gain, and it should be at least 2.
2. **Units are large** compared with the time to brief, set up, merge and test them.
3. **Each file has one owner,** including shared lists, lock files and migrations.
4. **Interfaces are fixed,** committed and tested before the split. Every writer starts from that commit.
5. **Isolation is real.** Each writer has its own worktree, and its own temporary folder, port and test data where needed. All worktrees belong to [one system](several-systems.md).
6. **A strong common test suite** covers the places where units meet.
7. **One integrator**, a person or one agent named in the run brief, merges the units one at a time, in dependency order, and tests after each merge.
8. **A person has time** to review the results when they arrive.
9. **The cost is accepted:** often two to four times the tokens.

### How to find the best possible gain

An arrow means "is needed by". This plan has six units:

```mermaid
flowchart LR
    U1["Unit 1<br/>shared types"] --> U2["Unit 2"]
    U1 --> U3["Unit 3"]
    U1 --> U4["Unit 4"]
    U2 --> U5["Unit 5"]
    U5 --> U6["Unit 6<br/>integration"]
    U3 --> U6
    U4 --> U6
```

The longest chain is 1 → 2 → 5 → 6, so it has four units. Six divided by four is 1.5. Even with perfect work and free merges, parallel writers could make this plan at most 1.5 times faster. That is below 2, so one writer is the better choice.

### How many writers

Start with two writers. More than four rarely helps on one code base.

Do not start units that lie behind an open [gate](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/GLOSSARY.md). If the approval changes something, all their work is lost.

## Several projects at once

Two projects do not share files, so give each one its own session and its own state. They still share your usage limit and your attention. The number of results that you can review is the real limit.

## Estimate before you split

`time = preparation + longest chain + merges and tests + expected repairs + waiting for people`

Split only if this is clearly shorter than one writer. A useful mixed plan is: shared base first, independent units in parallel, integration last.

## A clean merge is not proof

Two changes can merge without a conflict and still break each other, for example when one changes a function that the other calls. Always test the combination.

## Try this first

Other steps save time with less risk than more writers. Try them first: [saving time and tokens](time-and-tokens.md).

## Evidence

[Parallel work](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/parallel-work.md). The nine conditions are derived from the findings; they have not been tested as a set. The advice on gates and on several projects is a judgement.
