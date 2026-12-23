# Which external orchestration tools add something that the harness itself does not, for running an approved plan?

Researched: 2026-12-22

## Short answer

For a user of Claude Code on native Windows, no tool here earns "adopt". Claude Code now documents parallel sessions, separate worktrees, phone control, scripted runs and pull request repair [S1–S8]. The clearest remaining gap is **durable task state**: a record of units, dependencies and acceptance checks that outlives a session. Backlog.md fills it, and a plan file in git may be enough. A second gap is a **driver that pauses for human approval and resumes from disk**. Bernstein and Conductor address parts of it, but both run a full-tool Claude worker with permission checks bypassed. Confidence: moderate. Features and defaults come from raw documentation and source code, but nothing was run.

## Findings

"Worktree" means a second checkout of the same git repository. "Harness" means the program that runs the agent, such as Claude Code.

### 1. The harness already covers most of the list

Strength: strong for documented behaviour; not tested.

| Gap | What Claude Code documents | What is left |
|---|---|---|
| Parallel sessions | Agent view (`claude agents`) lists background sessions and those needing input. Research preview [S1] | Claude sessions only |
| Isolation of files | Background sessions move to their own worktree before editing [S1] | On native Windows, no Bash sandbox: it needs WSL2 [S7] |
| Remote control, notification | Phone and browser control, with push messages [S2] | Needs a claude.ai subscription; API keys are not supported [S2] |
| Driver for the next unit | `/goal` repeats turns until a model judges a condition met [S3]. A dynamic workflow is a script that starts subagents [S4] | A workflow takes no user input mid-run except permission prompts. After an exit it continues only when relaunched [S4] |
| Merge handling | `/ship` and `/steward` work on failing checks, comments and conflicts; the user merges [S5] | We found no documented queue that merges local parallel branches in order |
| Task state | A task list can be shared through a named directory [S6] | The list stays empty by default on models newer than those listed (Opus 4.7, Sonnet 4.6, Haiku 4.5) [S6]. It is stored outside the repository |

Agent teams share a list with dependencies, but they are experimental, and task status can lag and block dependent tasks [S8].

### 2. The nine tools, and two additions

Strength: strong for licence, release and source-code defaults; vendor claim for feature quality. "Latest" means the latest stable release seen on the research date.

| Tool and repository | What it does; gaps filled | Licence; latest; activity | Native Windows | Harnesses |
|---|---|---|---|---|
| **Backlog.md** `MrLesk/Backlog.md` [S9] | Markdown tasks in git, with dependencies, a "ready" filter and acceptance criteria. Task state | MIT; 2.0.5, 21 Dec 2026; very active | Yes, binaries | Any agent with a command line |
| **Herdr** `herdrdev/herdr` [S10] | Terminal manager that shows each agent as working, blocked or idle. Parallel sessions, notification, remote access by SSH | Apache-2.0; 0.9.5, 14 Oct 2026; preview build 5 Dec | Yes, "generally available"; some parts partial | Many, including Claude Code and Codex |
| **Happy** `slopus/happy` [S11] | Phone, web and desktop control through an encrypted relay. Remote control, notification | MIT; CLI 1.2.8, 7 Dec 2026; very active | Desktop installer; open Windows bugs | Claude, Codex, Grok, others |
| **Bernstein** `sipyourdrink-ltd/bernstein` [S12] | Runs a YAML plan with a scheduler that uses no model; checks, then merges. Task state, parallel, driver, merge, worktrees | Apache-2.0; 4.1.2, 19 Dec 2026; very active, one maintainer, "beta" | Listed as supported; native check of the demo "still pending" | 55 adapter names |
| **Agent Orchestrator** `OrchestratorInc/agent-orchestrator` [S13] | Desktop app: a main agent plans and starts workers, and returns CI failures and conflicts to them. Parallel, remote, merge, worktrees | Apache-2.0; 0.16.2, 19 Dec 2026; nightly builds | Yes, desktop app | Claude Code, Codex, many others |
| **Emdash Classic** `generalaction/emdash` [S14] | Desktop app for agents in worktrees, with diffs and pull requests. Parallel, worktrees, merge from the interface | Apache-2.0; 1.2.22, 21 Dec 2026; very active | Yes, installer | Claude Code, Codex, others |
| **Microsoft Conductor** `microsoft/conductor` [S15] | Runs agent steps from a YAML file, with fixed routing, human gates and checkpoints. Driver | MIT; 0.1.57, 18 Dec 2026; very active | Yes; tested in its CI | Copilot, OpenAI, Claude; Claude Agent SDK is experimental |
| **Claude Squad** `smtg-ai/claude-squad` [S16] | Terminal list of agents in tmux and worktrees. Parallel, worktrees | AGPL-3.0; 1.0.20, 20 Aug 2026; last commit 13 Nov | No in practice (finding 4) | Claude Code, Codex, Gemini, Aider |
| **Lince** `RisorseArtificiali/lince` [S17] | Terminal dashboard plus an operating-system sandbox. Parallel, real isolation | MIT; 0.0.5, 5 Oct 2026; last commit 29 Nov | No: Linux, macOS experimental; WSL refused | Claude Code, Codex, Gemini, others |
| *Added:* **Orca** `stablyai/orca` [S18] | Desktop app with worktrees, a phone app and experimental tasks with dependencies. All six gaps in part | MIT; 1.4.318, 22 Dec 2026; daily releases | Yes, installer | Any terminal agent |
| *Added:* **Agent of Empires** `agent-of-empires/agent-of-empires` [S19] | Terminal and web dashboard; optional containers. Parallel, remote, isolation | MIT; 1.30.0, 18 Dec 2026; very active | No: WSL2 only | Many |

### 3. Permissions, exit cost and verdict

Strength: strong where a default is quoted from source or documentation; exit cost is mostly inference.

| Tool | Permissions and safety | Exit cost | Verdict and reason |
|---|---|---|---|
| Backlog.md | Writes task files and, if accepted, a section in the agent instruction files. Runs no agents [S9] | Low: plain Markdown | **Try**: it fills the clearest gap without touching permissions |
| Herdr | Owns the terminals. Agents can start and prompt other agents through it. Integrations edit agent configuration [S10] | Low: uninstall commands exist | **Watch**: useful mainly when two or more harnesses run together |
| Happy | Background service and a relay server. Turning on its experimental sandbox forces Claude into `bypassPermissions` [S11] | Low | **Skip**: Remote Control covers this for subscribers |
| Bernstein | Its Claude adapter starts workers with `bypassPermissions`. The default worktree shares the host [S12] | Medium: own plan format and run records | **Watch**: closest fit to "execute this plan", but too much trust in a one-maintainer beta |
| Agent Orchestrator | Claude's default follows the user's settings; the newer orchestrator itself runs with permissions bypassed. Usage data includes the GitHub username unless turned off [S13] | Medium: state in a local database | **Watch**: strong pull request loop, but its main agent wants to plan again |
| Emdash Classic | Auto-approve is off by default. Adds hooks to user configuration [S14] | Low to medium: local database, normal branches | **Skip**: its makers say new development has moved to Emdash 2.0 |
| Conductor | By default, Claude Agent SDK steps get no built-in tools. Enabling the full set uses `bypassPermissions` [S15] | Medium: workflows need rewriting | **Watch**: good gates and resume, but its full Claude Code route is experimental |
| Claude Squad | `--autoyes` accepts prompts; it is off unless requested [S16] | Low | **Skip**: it does not start sessions on native Windows |
| Lince | Starts Claude with `--dangerously-skip-permissions`, inside its sandbox [S17] | Low to medium | **Skip**: no native Windows support |
| Orca | Starts every supported agent with its permission bypass on; the user can change this [S18] | Medium | **Watch**: broad, but the default is unsafe on an unprotected host |
| Agent of Empires | Containers are optional [S19] | Low: ordinary tmux sessions | **Skip**: no native Windows support |

### 4. A published Windows file does not prove Windows support

Strength: moderate. Claude Squad ships a Windows binary. An open issue reports that every new session fails there, because the terminal library has no Windows support [S16]. The report concerns 1.0.17; the current source calls the same library, so we infer that the fault remains.

### 5. "A worktree is the sandbox" is not a safe assumption

Strength: strong. Orca says it treats the worktree as the sandbox [S18]. Bernstein says the opposite about its own default: commands still run with host permissions [S12]. Claude Code's documentation reserves `bypassPermissions` for isolated containers and virtual machines [S20]. A worktree prevents file collisions. It does not protect the computer, credentials or network.

### 6. Names and versions move quickly

Strength: strong. Older addresses of Agent Orchestrator (ComposioHQ) and Bernstein redirect to new owners. Emdash is now two products; this note covers the open-source Classic app. We are reasonably sure of all nine identifications. Lince was the least clear: we matched it by its description.

Backlog.md 2.0 appeared on 19 December 2026 and had five patch releases by 21 December. It **removed its MCP server**, a plug-in interface for agents. The first project command, even a listing, can rewrite 1.x files without asking [S9].

## What this means for choosing a run shape

All points here are inference.

**What a plain Claude Code user really lacks:**

1. A record in the repository of what is done, blocked, ready and verified.
2. A sequence that stops for approval between units and survives a closed session.
3. An ordered way to integrate parallel local branches, with tests after each merge.
4. Operating-system isolation on native Windows. None of the Windows-ready tools clearly supplies this by default.

**The smallest set:**

- **Default: no external tool.** Keep the approved plan in git, with a status and evidence line for each unit. Use one session or fresh subagents, plus the harness's worktrees. Integrate one branch at a time and run the tests after each.
- **Add only Backlog.md** when the plan has many dependent units, several sessions or several harnesses. Do not keep status in both places.
- **Use Remote Control** for absence from the desk, before adding a relay.
- **Use WSL2, a container or a virtual machine** if a run needs permissions bypassed.

An external driver suits many similar units, not one tightly connected change. Prefer one that accepts the approved plan as input: a tool that plans again can drift from it.

## Disagreements and limits

- Bernstein's install page lists Windows as supported, while another page says native verification of its demo is pending [S12].
- Conductor and Bernstein promise deterministic *routing*. That does not make the agents' code deterministic or correct.
- We found no controlled evidence that these tools improve quality, time or token use on long changes. We did not search deeply for it.
- We read selected files, not full code bases. A permission default can differ by agent, mode or version.

## To test ourselves

1. On one plan with 8 to 12 dependent units, does Backlog.md reduce wrong restarts compared with a status table in the plan?
2. Does a closed and resumed Claude Code workflow on native Windows skip completed units correctly?
3. With three parallel branches, which failures appear only after merging?

## Sources

Sources are first-party, except the user report in S16. Repository files were read at the default branch between 21 and 22 December 2026. Release dates and licences come from the GitHub API.

| ID | Source and link | Date or version | How read | Type |
|---|---|---|---|---|
| S1 | [Agent view](https://code.claude.com/docs/en/agent-view.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S2 | [Remote Control](https://code.claude.com/docs/en/remote-control.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S3 | [Goal](https://code.claude.com/docs/en/goal.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S4 | [Dynamic workflows](https://code.claude.com/docs/en/workflows.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S5 | [`/ship` and `/steward`](https://code.claude.com/docs/en/ship-command.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S6 | [Interactive mode, task list](https://code.claude.com/docs/en/interactive-mode.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S7 | [Bash sandboxing](https://code.claude.com/docs/en/sandboxing.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S8 | [Agent teams](https://code.claude.com/docs/en/agent-teams.md) | Read 2026-12-22 | Raw text, parts | Official docs |
| S9 | [Backlog.md](https://github.com/MrLesk/Backlog.md), [2.0 upgrade guide](https://github.com/MrLesk/Backlog.md/blob/main/MIGRATING-TO-2.0.md), [releases](https://github.com/MrLesk/Backlog.md/releases) | 2.0.5 | Raw text | Repository |
| S10 | [Herdr](https://github.com/herdrdev/herdr), its Windows, integration and skill pages under `docs/preview` | 0.9.5; preview docs of 2026-12-05 | Raw text | Repository |
| S11 | [Happy](https://github.com/slopus/happy), [permission resolution](https://github.com/slopus/happy/blob/main/docs/permission-resolution.md), [desktop app](https://github.com/slopus/happy-desktop), issue titles | CLI 1.2.8 | Raw text; the permission page still names removed app files, so it may be partly old | Repository |
| S12 | [Bernstein](https://github.com/sipyourdrink-ltd/bernstein), install, first-run, plans, limitations and sandbox pages, `adapters/claude.py` | 4.1.2 | Raw text, parts | Repository |
| S13 | [Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator), `docs/STATUS.md`, `agentconfig.go`, `manager.go`, [installation](https://docs.orchestrator.inc/installation) | 0.16.2 | Raw text, parts; installation page as summary | Repository, docs |
| S14 | [Emdash Classic](https://github.com/generalaction/emdash), `agents/architecture/settings.md`, [Classic page](https://emdash.com/classic) | 1.2.22 | Raw text; Classic page as summary | Repository, product page |
| S15 | [Conductor](https://github.com/microsoft/conductor), CLI reference, Claude Agent SDK developer page and provider source, CI file | 0.1.57 | Raw text, parts | Repository |
| S16 | [Claude Squad](https://github.com/smtg-ai/claude-squad), `session/tmux/pty.go`, [issue 275](https://github.com/smtg-ai/claude-squad/issues/275) | 1.0.20; issue of 2026-04-07 | Raw text | Repository, user report |
| S17 | [Lince](https://github.com/RisorseArtificiali/lince), `registry.d/claude.toml` | 0.0.5 | Raw text | Repository |
| S18 | [Orca](https://github.com/stablyai/orca), its agent session, orchestration and install pages | 1.4.318 | Raw text, parts | Repository |
| S19 | [Agent of Empires](https://github.com/agent-of-empires/agent-of-empires) | 1.30.0 | Raw text (README) | Repository |
| S20 | [Permission modes](https://code.claude.com/docs/en/permission-modes.md) | Read 2026-12-22 | Raw text, parts | Official docs |

## Not verified

- Emdash 2.0: early access by waitlist, so not evaluated.
- Lince developer's post (artificialcode.substack.com): seen only in search results; used to find the repository.
- claude-coordinator (PyPI): a search result describes a merge queue that rebases and tests. Not opened. It is a lead for the merge gap.
- SwarmGit, orc, termic, hive: found in search, not opened.
- Actual Windows behaviour of every tool: nothing was installed.
- No page was refused. One guessed file, a security policy in the Happy repository, does not exist.
