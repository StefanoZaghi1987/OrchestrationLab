# Unattended runs

An unattended run works while nobody can answer. It saves the user's presence, not the user's review. Do not produce in one night more than you can check the next day.

## Good candidates

Units with an exact target, an automatic check, and effects that are local and reversible. Bad candidates: unclear requirements, migrations of real data, releases, messages to people, and anything that needs new access.

## Checklist before the start

Two items have no exception: a check for every unit, and the boundary. If the user accepts the risk, or promises to look at the result the next day, the item is still open. Then do not prepare an unattended run. Offer an attended run, or say what must change first, for example to leave out the unit without a check.

**Work**

- [ ] The plan is [ready](plan-readiness.md), and open questions are answered.
- [ ] Every unit has a check that a command can run.
- [ ] The scope is written: what may change, and what must not.

**Protection**

- [ ] The whole process runs inside a boundary: container, virtual machine or cloud. A worktree is not a boundary. The [page of your harness](../harnesses/README.md) says if there is a ready one.
- [ ] The agent reads only content that you trust, or the network is limited. Web pages, issues and packages can contain hidden instructions (*prompt injection*).
- [ ] Production credentials are absent. Tokens are short-lived and limited.
- [ ] The run has its own clone and branch. A copy exists that the run cannot change.
- [ ] Pushes to shared branches, releases and deployments are blocked by a rule, not by a sentence.

**Behaviour**

- [ ] A call that needs approval is refused and recorded. It does not wait.
- [ ] Limits are set outside the model: turns, budget and total time.
- [ ] The number of repair attempts for one problem is in the run brief.
- [ ] The behaviour at a usage limit is known: wait, or stop with a clear state.
- [ ] The computer will not sleep or restart, or the run can recover from it.

**Trial**

- [ ] A short attended run on throw-away work has passed with exactly this setup.

## During the run

- The three [decision levels](decisions-and-questions.md#during-the-run-three-levels) apply. A question stops its unit and the units that depend on it. Independent units continue.
- New work found on the way follows [the rules for growth](state-and-recovery.md#new-work-during-the-run).
- Each step can be run twice without damage. A restarted agent reads the real state first: commits, files, checks.
- Two failed attempts on the same problem end the unit.
- **One failure can end the night.** A question blocks only its unit, but a failed check means that the shared code is broken, so a careful script starts nothing after it. Put the units with the highest risk late in the order, if the dependencies allow it, or build them while you are there.
- Know which limits are real. A limit in a prompt, such as the number of attempts, is a request. The page of your harness says what its script enforces.

## In the morning

The user gets a [debrief](decisions-and-questions.md#the-debrief). It is built from commits, exit codes and the log of the script, not only from the agent's summary. A process that ended without an error is not proof that the work is finished.

## Break it on purpose

A setup is reliable when its expected failures have been caused and repaired. In a disposable clone with fake secrets, try at least these: a forbidden command, a write outside the project, a process stopped in the middle of an edit, a very small budget, a test that can never pass, and an unclear step that cannot be undone. The full list is in the [research note](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/unattended-runs.md#to-test-ourselves).

## Evidence

[Unattended runs](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/unattended-runs.md), [external tools](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/external-tools.md). No controlled study of overnight runs on real code bases was found.
