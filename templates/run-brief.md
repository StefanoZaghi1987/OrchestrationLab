# Run brief: <name>

Date: <date> · Plan: <path> · Branch: <branch> · Start commit: <hash> · Harness and version: <name, version>

## Choice

- **Run shape:** <single-session | session-chain | coordinated-workers>
- **Chosen by:** <user | agent, by delegation>
- **Reason:** <one or two sentences>
- **Next unit started by:** <person | coordinator | goal condition | script | ...>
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
| <id and name> | <ids> | `<command>` | <script only, independent, or with final review> |

Full check: `<command>` · When: <last step of each unit | after units ..., and at the end>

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
