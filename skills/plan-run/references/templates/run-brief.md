# Run brief: <name>

Date: <date> · Plan: <path> · Branch: <branch> · Start commit: <hash> · Harness and version: <name, version> · Version of `plan-run`: <version, or "not used">

## Choice

- **Run shape:** <single-session | session-chain | coordinated-workers>
- **Chosen by:** <user | agent, by delegation>
- **Reason:** <one or two sentences>
- **Next unit started by:** <person | coordinator | goal condition | script | ...>
- **Start:** <the words or the complete command that start the next unit. For a path outside the project, write `<path to plan-run>`>
- **Hand-over:** <manual | with a context alarm | by structure, one session per unit>
- **Presence of the user:** <attended | unattended, from ... to ...>
- **Integrator:** <only with parallel writers: person or agent>
- **Execution skill:** <none | name, and which rule wins where it differs from this file>
- **Models by role:** <default, or role: model>

## Alternatives considered

| Alternative | Time | Tokens | Main risk | Why not |
|---|---|---|---|---|
| <shape and options> | <estimate or "no data"> | <estimate or "no data"> | <risk> | <reason> |

## Scope

- **May change:** <folders, files, modules>
- **Must not change:** <files, interfaces, data, existing tests>
- **Never without the user:** push to shared branches, release, deployment, real data, <...>

## Units and checks

| Unit | Depends on | Check command | Review |
|---|---|---|---|
| <id and name> | <ids> | `<command>` | <script only or independent> |

Groups, only for a script with short coordinators: <group 1: units, group 2: units, ... | from the backlog>

Full check: `<command>` · When: <last step of each unit | after units ..., and at the end>

Final review: <no | yes, and the reason>

## Rules for the session that builds

Keep this section as it is. With workers, the coordinator follows it. For each unit, it fills a copy of `unit-brief.md` as `unit-<id>-brief.md` in this folder, and the worker writes `unit-<id>-report.md` next to it, from `unit-report.md`. Commit the brief before the worker starts, and the report with the state file.

"State file" here also means the task tracker that it names: write each fact in one of the two.

- **Before a unit:** mark it "in progress" in the state file.
- **Test first:** write a test for the new behaviour, see it fail, then build. If a test cannot show the change, say why in the state file.
- **Decide** what is local, easy to undo and inside the plan.
- **Decide and record** if several answers are reasonable and the effect is wider: the decision, its reason, and what changes if it is wrong. Name the decision also next to each unit that builds on it.
- **Stop and ask** if the choice changes the plan, a public interface or stored data, needs new access, or cannot be undone. Go on only with independent units.
- **Write in the state file at once:** each recorded decision, question, refused action, check that did not run, and change to an existing test.
- **Review of a unit,** if the table asks for one: start a fresh agent that changes nothing. Give it the request, the diff and the check. It reports only errors that it can prove. Repair them once, together, and run the check again. A true finding that is no error goes under "Minor findings" in the state file. Review again only after a large repair or for a failure that can be reproduced.
- **"Done"** needs a passed check on a commit, and the review if the table asks for one. Then commit the state file. A final review is not a missing review: the debrief starts it.
- **At the end or at a planned stop:** stop and tell the user that the debrief is next, before the merge: `plan-run debrief`.

## Limits

- Repair attempts for one problem: <2>
- Units in this run: <number>
- Growth limit: <at most 2 units added without asking>
- Time, turns or budget: <values, and what enforces them>
- Alarm for context size: <value, or none>
- At a usage limit: <wait | stop>

## Doubts settled before the start

| Question | Answer |
|---|---|
| <question> | <answer> |

## Boundary and permissions

- Runs in: <this computer | container | virtual machine | cloud> · System: <Windows | Linux | WSL | macOS>
- A call that needs approval: <the user answers | it is refused and recorded>
