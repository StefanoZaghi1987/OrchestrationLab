# Which built-in Claude Code mechanisms are useful for running a plan, what are their exact limits, and which combine well?

Researched: 2026-12-22. Reference version: 2.1.355.

## Short answer

The best-supported base is a plan file and git commits as state, one fresh context per phase, a Stop hook that runs the real checks, and a separate reviewer. Subagents can nest three layers deep by default. The status line is **not** the only live source of context size: mods (plugin code that runs inside Claude Code) can read it too, and since 2.1.333 they can also clear the conversation. Ordinary hooks cannot clear, and get no reading of the fill during a run. Confidence is high for limits, because they come from the raw official documentation. It is low for how well combinations work: nothing was run, and the documentation has no measured quality results.

## Findings

All statements are **documented behaviour** unless marked otherwise.

### Overview

"Attended" means a person should be there. Verdicts are **inference**, for executing an approved plan.

| Mechanism | What it does and its limit | Fails how | Attended? | Verdict |
| :- | :- | :- | :- | :- |
| `/clear` | New empty conversation; the old one can be resumed [S1] | Anything not on disk is not carried over | Attended | Use between phases |
| `/compact <focus>` | Replaces history with a guided summary [S1] | Details can be lost | Attended | Use with care |
| Auto-compaction | About 367K tokens on current 1M models; window can be set from 100K [S2] | Can happen in the middle of a task | Both | Use as safety net |
| `/rewind` | Restores code or conversation, or summarizes part; 100 checkpoints [S3] | Misses most subagent edits and files changed only by shell | Attended | Use with care; git is the real undo |
| `/goal` | A small model checks a condition after each turn; 4,000 characters [S4] | Judges only what the conversation shows | Both | Use |
| `/loop` | Repeats a prompt; 1-minute minimum, 50 tasks, 30-day expiry [S5] | Fires only while the session is open and idle | Both | Not needed, except to poll CI |
| Desktop / cloud scheduled tasks | Minimum 1 minute / 1 hour [S5] | Desktop needs the app open and computer awake; cloud uses a fresh clone | Unattended | Not needed |
| `claude -p`, `--resume` | One non-interactive run, optionally continued [S6] | Stops background agents after 10 idle minutes, with exit code 0 | Unattended | Use for scripted phases |
| Dynamic workflow | A script runs agents: 16 at once, 1,000 per run [S7] | No user input mid-run | Unattended after start | Use with care |
| Background subagent | Own context, returns a report; 64 at once [S8] | Vague brief or report loses detail (inference) | Both | Use |
| Nested subagents | 3 layers by default [S8] | Harder to observe (inference) | Both | Use with care; 2 layers are enough for most plans |
| Agent teams | Peers with messages; experimental, off by default [S9] | Not restored on resume; no worktree isolation | Attended | Avoid |
| Background session | Runs without a terminal; research preview [S10] | Stops at shutdown | Both | Use with care |
| Cloud session | Runs on a remote machine from a clone [S11] | Files only on a reclaimed machine are lost | Unattended | Use with care |
| `/batch` | Splits work into 5 to 30 units, one worktree and usually one PR each [S1] | Makes its own plan | Approval, then unattended | Avoid for dependent steps |
| Stop hook | Script can refuse the end of a turn [S12] | Overridden after 8 blocks in a row without a tool call | Both | Use |
| `/code-review` | Bug review in a fresh subagent [S13] | Default scope may not match a phase | Both | Use |
| Reviewer subagent | Your own review brief [S14] | Finds "something" every time | Both | Use, against the plan |
| Worktree isolation | Separate files and branch per agent [S15] | Starts from the wrong base by default | Both | Use for parallel writers |
| Task list | Checklist; absent by default on newer models [S16] | Stays empty | Both | Not needed |
| Auto memory | Loads 200 lines or 25KB of its index [S17] | Not a progress record (inference) | Both | Not needed |

### Ending a context

**Auto-compaction.** Current 1M models use an `auto` window of 400K, and compaction runs at about 367K. Set the window with `/autocompact`, `--autocompact`, `autoCompactWindow` or `CLAUDE_CODE_AUTO_COMPACT_WINDOW`; the variable normally wins. The 400K default needs 2.1.334 or later [S2]. A subagent definition can set its own smaller window (2.1.296) [S8].

**Idle compaction.** By default, a conversation above 200,000 tokens on the one-hour cache can be compacted after about an idle hour. `idleCompaction: false` stops it [S18].

**What survives.** The root CLAUDE.md, rules without a path filter, auto memory and the plan-mode plan are reloaded from disk. For other files, Claude gets only the paths of up to five recently modified ones. Background subagents keep running [S19]. Of each invoked skill, only the first 5,000 tokens return, with 25,000 tokens for all skills together, most recent first. Older skills can disappear [S31]. So a hook or CLAUDE.md must point to a plan kept in an ordinary file, and a lasting rule should not live only in a skill (inference).

**Clear on approval.** `showClearContextOnPlanAccept` adds an option to start from the approved plan alone [S18].

### Who can see context size?

| Source | Current fill? |
| :- | :- |
| Status line | Yes. Since 2.1.336 its `used_percentage` is relative to the auto-compact window, not the full model window [S20] |
| Mod: `$.session.usage()` or the `session.measure` event | Yes; the event fires after each main turn [S21] |
| PostToolUse, Stop, SubagentStop | No. Since 2.1.345 they get `context_window_size`, the **maximum**, not the use [S12] |
| PreCompact, PostCompact | No number, but `auto` tells you the threshold was reached [S12] |
| SessionStart, PreModelSwitch | `context_tokens`, but only on resume or fork, or when the model changes [S12] |
| Transcript file | Not supported: the format is internal and can change, and the file may lag [S23][S12] |

### Can an automatic handoff be built?

Four routes use documented parts. Only the hook of route 4 and a small case of route 3 were tested ([own tests](#own-tests)).

1. **Same session, summarized.** Set a smaller window. A PreCompact hook prints summary instructions (10,000 characters at most). After compaction, a SessionStart hook with matcher `compact` adds the plan position back [S12][S24]. The result is a summary, not a clean context.
2. **Clean context through a mod.** `session.measure` reports the fill, `$.session.load({ messages: [] })` clears, and `$.prompt.submit` starts the next turn [S21][S22]. Clearing works only between turns and only in the terminal [S21]. Mods run with the user's full permissions [S25].
3. **Clean context through an outer script.** Start one new `claude -p` per phase and read the state from files [S6].
4. **An alarm, then a person.** A mod reads the size and adds a message for Claude [S21]. Without mods, the status line can write the size to a file, and a `PostToolBatch` hook reads it [S12][S20]. A plugin brings its mods and hooks with it, but it cannot set the main status line [S35]. Claude finishes the unit and saves the state; the person clears.

**What is missing:** no ordinary hook can clear a conversation, or receives the current fill while work goes on. `/loop` cannot run `/clear`; it arrives as plain text [S5]. A SessionStart hook's `initialUserMessage` does not cover interactive terminal sessions [S12].

### Continuing the work

**`/goal`** wraps a prompt-based Stop hook. Its evaluator cannot run commands or read files. Evaluation waits while a subagent or background command runs. A check-in comes after 30 minutes, the next one an hour later, then one every two hours. `CLAUDE_CODE_GOAL_CHECKIN_MINUTES` changes the first interval, and `0` turns check-ins and automatic retries off. It also works in one `claude -p` call [S4]. `/clear` removes the goal; `--resume` restores it, but resets its turn count and timer. To bound it, write a limit into the condition, such as "or stop after 20 turns" [S4].

**`claude -p`** in Manual mode denies calls that need approval. `--max-turns` has no default limit, and spend can pass `--max-budget-usd`. The 10-minute wait is set by `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`; `0` removes it [S6][S26][S27].

Facts for a script that calls `claude -p`:

- **Input.** It reads standard input [S6]. Inside a shell loop that reads a list from standard input, it can swallow the rest of the list (inference). Give it an empty input.
- **Result.** With `--output-format json`, read `is_error`: `subtype` can still say `success` after a rate limit. `--json-schema` puts checked data in `structured_output` [S6].
- **What it loads.** Without `--bare`, it runs the project's hooks and connects its MCP servers, even in a folder that was never trusted. With `--bare`, it skips hooks, skills, subagents, MCP servers, auto memory and CLAUDE.md, and does not use the subscription login [S6].
- **Slow commands.** A foreground command has 2 minutes by default (`BASH_DEFAULT_TIMEOUT_MS`). When a long command of a subagent moves to the background at this limit, the run can exit with code 0 before the command ends [S6][S26].
- **Interrupted turn.** `CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1` continues a turn that was cut off when the session is resumed. It is documented for SDK mode [S26].

**Auto mode** in an interactive session pauses after 3 blocks in a row or 20 in total, and asks the user again. A `-p` run with nothing to answer prompts keeps working past these limits, with the blocked actions denied. With `permissions.denyInsteadOfPrompting` on, the turn ends after 20 refused calls in a row [S28][S18]. So an interactive "unattended" session can stop and wait (inference).

**Workflows.** For approval between stages, run each stage as its own workflow. A relaunch in the same session reuses finished results; a fresh session starts over. A stalled agent restarts, but its file changes stay. A usage-limit pause works in interactive sessions, not in `-p` or background sessions [S7].

**Subagents.** The depth setting is `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, default **3** layers below the main conversation; `1` turns nesting off. It was 1 in 2.1.217 and 2.1.218. The concurrency setting is `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`, default 64, or 32 with 4 GB of memory or less (2.1.349) [S26]. In interactive sessions, Claude cannot wait in the foreground while fork mode is on, which is the default; the report arrives as a completion notice in a later turn [S8].

**What a subagent knows.** A normal subagent starts without the conversation, but with the CLAUDE.md files and the git status. The built-in Explore and Plan agents start without both [S8].

**Forks.** A fork is a subagent that inherits the whole conversation. With fork mode on, Claude can start one on its own. A deny rule `Agent(fork)` stops only the forks. `CLAUDE_CODE_FORK_SUBAGENT=0` turns fork mode off, which also lets Claude wait for a subagent [S8][S26]. A worker that must start clean should not be a fork (inference).

**Background sessions.** After code changes in a worktree that Claude entered, Claude commits without asking and pushes the branch if there is a remote. It opens a draft pull request when the task calls for it. Git instructions in the task or in CLAUDE.md win [S10].

**Away from the computer.** A cloud session clones the GitHub remote at the current branch, so local commits must be pushed first [S11]. The project's `CLAUDE.md` comes with the clone. The user's own `~/.claude/` files, user plugins, and MCP servers added at local or user scope do not [S33]. Remote Control only shows a session that runs on the local computer, which must stay on [S34].

**Permission rules.** "Yes, and don't ask again" saves a rule for a command in `.claude/settings.local.json`. Rules are read in the order deny, ask, allow, so a broad deny rule wins over a narrower allow rule [S32].

**Agent teams.** When teams are enabled, a normal subagent that receives a name can become a teammate [S9]. The cost page gives about 7 times the tokens of a standard session when teammates run in plan mode (vendor figure, no method given) [S29].

### Verifying

- **Stop hook.** Exit code 2 sends Claude back to work. The cap of 8 blocks (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`) resets at every tool call [S12]. So it does not limit a loop in which Claude keeps editing and failing (inference). Add your own counter.
- **A hook can fail open.** Command hooks time out after 600 seconds by default, and on most events a timeout gives no decision [S12]. A slow test suite may therefore pass the gate silently (inference).
- **SubagentStop** can hold a subagent in the same way [S12].
- **`/code-review`** runs in the background in a terminal and in the foreground with `-p`. On Opus 5.5 or later it hides minor and pre-existing issues by default. Edits from a background `--fix` are mostly outside `/rewind`. Claude can start it, but cannot start `/verify` [S13][S5]. The cloud `ultra` version typically costs $5 to $25 after free runs [S30].
- **Reviewer against the plan.** Ask for correctness gaps and skip style: a reviewer asked for problems always finds some [S14].

### Parallel work

New worktrees start from the **remote default branch** (`worktree.baseRef: "fresh"`). They do not contain commits from your feature branch, even pushed ones (inference from the definition). Set `"head"` to start from local `HEAD`. A branch name is not accepted [S15]. Commit first in any case (inference).

Isolation has gaps: scripts can still write to the main checkout, and for PowerShell only the working directory is checked [S15].

### Own tests

Made on 2026-12-22 with version 2.1.355 on Windows, with a Haiku model.

- **Hook message.** In a `claude -p` session, a `PostToolBatch` hook read a size written before the start and returned `additionalContext`. Claude quoted the message word for word. The status line itself was not part of the test.
- **Alarm as a mod.** Tested on 2026-12-23, version 2.1.357, Windows, Team login, `claude -p`. A plugin hook on `tool.call` read `$.session.usage()` and sent a message with `$.session.append`. Claude quoted it. The same message from a hook on `classic.PostToolBatch` did not arrive: the built-in plugin `cc-plugin-sec-default` skipped the hook, and the session printed this. So a mod for all kinds of login should not depend on `classic.*` events.
- **A skill folder as a plugin.** On the same day, a folder with `SKILL.md` and `.claude-plugin/plugin.json` loaded as one skill and one plugin, with `--plugin-dir`. Without a login, its mod also loaded from `~/.claude/skills/` in a Linux container.
- **Chain of sessions.** A script built a plan of two tiny units in two `claude -p` sessions. The second one continued from the files alone.
- **Form of the JSON.** With `"verbose": true` in the user settings, `--output-format json` returned a list of events instead of one object. The pages S6 and S27 do not mention this.

## What this means for choosing a run shape

All of this is **inference**.

**Combinations that fit**

- Plan file + commit per phase + `/clear` + SessionStart hook that prints the plan position: the safest attended shape.
- `/goal` + auto mode + Stop hook: the hook checks facts, the goal checks completeness. Bound both.
- Outer script + one `claude -p` per phase + checks run by the script: the cleanest unattended shape.
- Implementer subagent, then a separate read-only reviewer.
- Workflow + worktrees with base `head`: for many independent, similar changes.

**Combinations that clash**

- `/goal` + `/clear`: the goal disappears.
- Worktrees + default base + dependent phases: agents miss earlier work.
- `claude -p` + long background agents: work is cut after 10 idle minutes.
- Subagent edits + `/rewind` as the undo plan: many edits stay.
- Small auto-compact window + very large instruction files: it can refill right after compaction [S2].

## Disagreements and limits

- The best-practices page says running out of context is now rare, and that giving the same task to a subagent does not improve the answer. It still recommends `/clear` between tasks and fresh reviewers [S14].
- The mod functions for usage and clearing are mainly described in the type file. It can differ from 2.1.355 [S21].
- Defaults change often. Recheck numbers after an update.
- All sources are from the vendor: they show what should happen, not how often it works.

## To test ourselves

1. **Nesting depth.** Ask a subagent to spawn a subagent, and repeat until refused. Expect three layers. Repeat with the setting at `2`.
2. **Depth in `-p`.** Give a nested background agent a 12-minute task. Check which work is lost, the exit code and stderr.
3. **Compaction handoff.** Set a 100K window and fill it during a phase. Check whether the next action matches the plan, with and without the SessionStart hook.
4. **Mod handoff.** At a chosen fill, clear and submit the next phase on native Windows. Check that no turn is lost and that it cannot loop.
5. **Stop hook limits.** Use a check that always fails while Claude keeps editing; count the turns. Repeat with a check that exceeds its timeout.
6. **Worktree base.** With one unpushed commit, start an isolated subagent under `fresh` and `head`, and compare `git log`.
7. **Goal honesty.** Let Claude claim that tests pass without running them. Record the verdict.

## Sources

All pages were downloaded on 2026-12-22 and searched as raw text; long pages were read in the relevant sections, not in full. Type: official documentation, unless stated.

| ID | Source and link | Date or version | How read | Type |
| :- | :- | :- | :- | :- |
| S1 | [Commands](https://code.claude.com/docs/en/commands.md) | live page | raw text | documentation |
| S2 | [Model configuration](https://code.claude.com/docs/en/model-config.md) | live page | raw text | documentation |
| S3 | [Checkpointing](https://code.claude.com/docs/en/checkpointing.md) | live page | raw text | documentation |
| S4 | [Goal](https://code.claude.com/docs/en/goal.md) | live page | raw text | documentation |
| S5 | [Scheduled tasks](https://code.claude.com/docs/en/scheduled-tasks.md) | live page | raw text | documentation |
| S6 | [Non-interactive mode](https://code.claude.com/docs/en/headless.md) | live page | raw text | documentation |
| S7 | [Workflows](https://code.claude.com/docs/en/workflows.md) | live page | raw text | documentation |
| S8 | [Subagents](https://code.claude.com/docs/en/sub-agents.md) | live page | raw text | documentation |
| S9 | [Agent teams](https://code.claude.com/docs/en/agent-teams.md) and [Agents compared](https://code.claude.com/docs/en/agents.md) | live pages | raw text | documentation |
| S10 | [Agent view](https://code.claude.com/docs/en/agent-view.md) | live page | raw text | documentation |
| S11 | [Cloud sessions](https://code.claude.com/docs/en/claude-code-on-the-web.md) | live page | raw text | documentation |
| S12 | [Hooks reference](https://code.claude.com/docs/en/hooks.md) | live page | raw text | documentation |
| S13 | [Local code review](https://code.claude.com/docs/en/code-review-local.md) | live page | raw text | documentation |
| S14 | [Best practices](https://code.claude.com/docs/en/best-practices.md) | live page | raw text | documentation, vendor advice |
| S15 | [Worktrees](https://code.claude.com/docs/en/worktrees.md) | live page | raw text | documentation |
| S16 | [Tools reference](https://code.claude.com/docs/en/tools-reference.md) | live page | raw text | documentation |
| S17 | [Memory](https://code.claude.com/docs/en/memory.md) | live page | raw text | documentation |
| S18 | [Settings reference](https://code.claude.com/docs/en/settings-reference.md) | live page | raw text | documentation |
| S19 | [Context window](https://code.claude.com/docs/en/context-window.md) | live page | raw text | documentation |
| S20 | [Status line](https://code.claude.com/docs/en/statusline.md) | live page | raw text | documentation |
| S21 | [Mod type declarations](https://raw.githubusercontent.com/anthropics/claude-code/main/mods/types/claude-code.d.ts) | main branch | raw text | source file |
| S22 | [Mods API](https://code.claude.com/docs/en/plugins/mods/api.md) and [changelog](https://code.claude.com/docs/en/changelog.md) (`$.session.load`: 2.1.333); terminal-only rule from S21 | up to 2.1.355 | raw text | documentation, release notes |
| S23 | [Sessions](https://code.claude.com/docs/en/sessions.md) | live page | raw text | documentation |
| S24 | [Hooks guide](https://code.claude.com/docs/en/hooks-guide.md) | live page | raw text | documentation |
| S25 | [Mods overview](https://code.claude.com/docs/en/plugins/mods/overview.md) | live page | raw text | documentation |
| S26 | [Environment variables](https://code.claude.com/docs/en/env-vars.md) | live page | raw text | documentation |
| S27 | [CLI reference](https://code.claude.com/docs/en/cli-reference.md) | live page | raw text | documentation |
| S28 | [Permission modes](https://code.claude.com/docs/en/permission-modes.md) | live page | raw text | documentation |
| S29 | [Costs](https://code.claude.com/docs/en/costs.md) | live page | raw text | documentation, vendor claim |
| S30 | [Ultrareview](https://code.claude.com/docs/en/ultrareview.md) | live page | raw text | documentation, vendor claim |
| S31 | [Skills](https://code.claude.com/docs/en/skills.md) | live page | raw text | documentation |
| S32 | [Permissions](https://code.claude.com/docs/en/permissions.md) | live page | raw text | documentation |
| S33 | [Cloud environments](https://code.claude.com/docs/en/cloud-environments.md) | live page | raw text | documentation |
| S34 | [Remote Control](https://code.claude.com/docs/en/remote-control.md) | live page | raw text | documentation |
| S35 | Plugins: [components](https://code.claude.com/docs/en/plugins/components.md), [loading](https://code.claude.com/docs/en/plugins/loading.md), [manifest](https://code.claude.com/docs/en/plugins/manifest-reference.md) | live page | raw text | documentation |

## Not verified

- Not opened: Claude Projects, Channels, the pull request steward and ship command pages, and the managed GitHub review pages. They concern work after the code is ready, or cloud coordination.
- Downloaded but not used: cross-session messaging (only the introduction was read), cloud and Desktop scheduled task pages (searched only), Agent SDK loop, and Code Mode.
- The base branch used by `/batch` worktrees is not stated in the text read.
- No page was refused or unreadable.
