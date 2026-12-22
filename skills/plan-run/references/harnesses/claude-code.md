# Claude Code

**Last checked:** 2026-12-22, version 2.1.355.

This page gives the commands, settings and limits for each part of [the method](../method/README.md). The facts come from the official documentation. Most were not tested here; where a part was tested, the page says so. Sources are in the research notes linked in each section. Defaults change often: compare your version with `claude --version`.

## Basics

| Topic | In Claude Code |
|---|---|
| Instruction file | `CLAUDE.md`. `AGENTS.md` is read directly only if there is no `CLAUDE.md`. To use both, put the line `@AGENTS.md` in `CLAUDE.md` |
| Skills | `.claude/skills/<name>/SKILL.md` in the project, called with `/<name>` |
| Subagents | Markdown files in `.claude/agents/`, with `name` and `description`. Useful optional fields: `tools`, `model`, `effort`, `maxTurns`, `isolation` |
| Settings, strongest first | Managed, `--settings`, `.claude/settings.local.json`, `.claude/settings.json`, `~/.claude/settings.json` |
| Environment variables | Outside that order: each one has its own rule |
| Model and effort | `--model`, `--effort` |
| Hooks | In the settings files. An interactive session runs them only after you trust the folder. On Windows they run in Git Bash, or in PowerShell if Git Bash is missing. The `shell` field chooses |

More: [portability](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/portability.md), [built-in mechanisms](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/claude-code-mechanisms.md).

## Context

| Goal | Use |
|---|---|
| End a context | `/clear`, or a new session |
| Compact with a focus | `/compact <what to keep>` |
| Set when automatic compaction starts | `/autocompact`, `--autocompact` or `autoCompactWindow`, from 100,000 tokens. Current 1M models compact at about 367,000 by default |
| Stop compaction of an idle session | `idleCompaction: false` |
| See how full the context is | Status line |

**After a compaction,** the main `CLAUDE.md`, rules without a path filter and auto memory are loaded again. Of each skill, only the first 5,000 tokens return, and older skills can disappear. So keep lasting rules in `CLAUDE.md`, not only in a skill.

**Show the state again after each compaction.** A `SessionStart` hook with the matcher `compact` adds its output to the new context. Let it print the state file, because a fixed text becomes old:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "compact",
        "hooks": [
          {
            "type": "command",
            "command": "cat \"${CLAUDE_PROJECT_DIR}/docs/runs/reports/state.md\""
          }
        ]
      }
    ]
  }
}
```

Change the path to that of your state file, and keep the output under 10,000 characters. Above that, Claude receives only a file path and a short preview.

More: [built-in mechanisms](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/claude-code-mechanisms.md#ending-a-context), [context boundary](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/context-boundary.md).

## Hand-over

The four levels of [automatic hand-over](../method/context.md#automatic-hand-over) in Claude Code. Automatic compaction is built in. **An automatic hand-over is not:** you add it with one of these setups.

| Level | Setup |
|---|---|
| Manual | Ask Claude to update the state file, then `/clear`, then "Read the plan, the run brief and the state file, and continue" |
| With an alarm | [`context_alarm.py`](#the-context-alarm): the status line saves the size of the context, a hook warns Claude |
| By structure | [`run_units.py`](#a-chain-of-sessions-with-run_unitspy): one new `claude -p` for each unit |
| By threshold | Only a mod (plugin code) can read the size **and** clear the conversation, and only in the terminal. Not built or tested here |

**Your own hand-over skill** can write a note, but it does not start a new session. If its `SKILL.md` contains `disable-model-invocation: true`, Claude cannot start it alone: you must type its name. A run with a state file [does not need the note](../method/context.md#hand-over-notes-and-the-state-file).

**A `Stop` hook** could refuse the end of a turn until the state is saved. It is not part of the setup: see [why](../method/context.md#should-a-mechanism-block-the-end) and [its limits](#verification).

### Why the alarm has two parts

Only two places see how full the context is during work: the status line and mods. A hook receives the **maximum** size, not the used one. A hook can speak to Claude, and the status line cannot. So a small file connects them:

```mermaid
sequenceDiagram
    participant S as Status line
    participant F as Small file
    participant H as Hook
    participant C as Claude
    participant U as You
    S->>F: Size after each answer
    H->>F: Reads it after each group of tool calls
    H->>C: Once above the limit: finish the unit, save the state
    C->>U: The state is saved, a new session can start
    U->>C: /clear, then "continue from the files"
```

### The context alarm

[`context_alarm.py`](../../scripts/context_alarm.py) contains both parts. Add this to `~/.claude/settings.json`, with the path of a copy that stays in place, because these settings apply to all your projects, and forward slashes also on Windows. On Linux, write `python3`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python \"<path to this skill>/scripts/context_alarm.py\" status"
  },
  "hooks": {
    "PostToolBatch": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"<path to this skill>/scripts/context_alarm.py\" hook --limit 200000"
          }
        ]
      }
    ]
  }
}
```

- **You already have a status line?** Keep it. Put its command after `--`: `… context_alarm.py" status -- bash ~/.claude/statusline.sh`. The script saves the size and shows your line. On Windows this needs Git Bash, where `bash` is the one of Git and not the one of WSL.
- **The limit is your choice.** 200,000 tokens is an example, not a proven value. Choose a limit well below the size at which your session compacts. If not, the alarm never rings. For a window of 200,000 tokens, this example is too high.
- It warns once, and again only after the size was below the limit. It ignores subagents, because their own size is unknown.
- It works in interactive sessions in the terminal. `claude -p` has no status line.
- It stores one number for each session in `~/.cache/orchestrationlab-context`, and no text.
- **Tested:** the message reached Claude in a real session, version 2.1.355 on Windows, with a size written by the script from sample data. The two parts together in a long session are not tested yet.

## Continuation

| Starter of the next unit | Use | Watch out for |
|---|---|---|
| A person | [Manual hand-over](#hand-over) | |
| Coordinator with workers | Subagents. The completion notice starts the next turn | Forks, see below |
| Goal condition | `/goal <condition>`, up to 4,000 characters | The judge sees only the conversation. Ask Claude to show the check result, and add "or stop after 20 turns". While a subagent works, the judge waits, with a first check-in after 30 minutes |
| Timer | `/loop`, at least 1 minute | Works only while the session is open and idle |
| Outer script | [`run_units.py`](#a-chain-of-sessions-with-run_unitspy), or your own | It cannot judge a wrong plan |
| Scripted workflow | Dynamic workflows, up to 16 agents at once | No questions to the user during a run |

### Workers

- A normal subagent starts without the conversation, but with `CLAUDE.md` and the Git status. The built-in Explore and Plan agents get neither, so write the needed rules in their brief.
- A **fork** is different: it inherits the whole conversation, and Claude can start one on its own. This fills the context that a worker should keep clean. Add `"Agent(fork)"` to `permissions.deny` to stop forks.
- By default, Claude cannot wait for a subagent in an interactive session. `CLAUDE_CODE_FORK_SUBAGENT=0` turns off fork mode and makes waiting possible.
- Subagents can start others, up to three layers below the main conversation. `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` allows one layer only.

### A chain of sessions with `run_units.py`

[`run_units.py`](../../scripts/run_units.py) is a small driver for the pattern [script chain](../method/patterns.md#script-chain). It works on Windows, Linux and WSL, and needs only Python 3.9 and Git.

Before you start:

- Use a branch that is not `main` or `master`, and commit the plan, `run-brief.md` and `state.md`.
- Choose a check that passes **now and after every unit**, such as the test suite of the project. The test of one future unit is the wrong choice: the script runs the check before the first session too. Each session runs the check of its own unit.

Then start it from the root of your project. On Linux and WSL, write `python3` if `python` is missing:

```shell
python <path to this skill>/scripts/run_units.py docs/runs/reports --check "npm test" --units 5 --minutes 180
```

The folder must hold a `run-brief.md` and a `state.md` from the [templates](../templates/README.md). For each unit, the script:

1. starts a new `claude -p` that builds the next ready unit, commits, and updates the state file;
2. verifies the facts: the same branch, no earlier commit removed, a new commit, no uncommitted change, and your check command passes. If the run brief asks for an independent review of the unit, the session starts a reviewer and must report that the review is done;
3. goes on, or stops with a reason.

| It stops when | Exit code |
|---|---|
| No unit is left and the check passes | 0 |
| The session failed, left changes, made no commit, left the branch or removed commits; the check fails or changes files; or a review is missing | 1 |
| It cannot start: a missing file, uncommitted changes, or the branch `main` or `master` | 2 |
| Every unit that is left waits for your answer. The message also says if a review is missing | 3 |
| The limit of sessions or time is reached | 4 |

- `--dry-run` shows the command and the prompt, and starts nothing. Begin with it. It needs the same files and the same clean branch, but it does not run the check.
- `--budget` and `--turns` limit each session. `--units` and `--minutes` limit the whole run. The defaults are 10 USD, 100 turns, 3 sessions and 120 minutes.
- `--permission-mode` is `auto` by default. `dontAsk` allows only approved tools, and `acceptEdits` accepts changes of files. In every mode, a call that needs your approval is refused and not asked, also when you are nearby. `--model` chooses the model of the sessions.
- **It does not push, but a session could.** The prompt forbids it, and auto mode can allow it. To prevent it, use a deny rule and protect the branch on the server.
- If you stop it with Ctrl+C or close a Linux terminal, it also ends the running session. After a hard kill, look for a `claude` process that is still running.
- **It keeps a log** of times, costs, session IDs and the reason of the stop, in `.git/run_units/<name of the run>.log` of the main repository, also when the run works in a worktree. The path is shown at the start. Git never commits it. The debrief can use it.
- It cannot prove a review. It knows only what the session says, and the state file must show the result.
- It never skips the permission checks and never retries. After a stop, look at the state file and Git, then start it again.
- It is not a [boundary](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/GLOSSARY.md). Stay near, or complete the [checklist](../method/unattended-runs.md#checklist-before-the-start) first.
- **Tested:** on Windows, version 2.1.355, with a Haiku model: a plan with two tiny units, and a unit whose review was still due. In the second case, the check passed, and the reviewer found the error that we had hidden. In WSL, only the tests without a model were run to the end. It was not tested on real work.

### Your own script with `claude -p`

This is the central command, in Bash, for one unit of a run with the name `reports`. In PowerShell, write it on one line and replace `< /dev/null` with `$null |` at the start:

```shell
claude -p "Read docs/plan.md, docs/runs/reports/run-brief.md and docs/runs/reports/state.md. Build the next ready unit, run its check, commit. Update the state file and commit it, then stop. If a question blocks the unit, record it in the state file and stop." \
  --permission-mode auto --permission-prompts none \
  --max-turns 80 --max-budget-usd 10 \
  --output-format json < /dev/null > result.json
```

- The limits are examples. Choose your own.
- **The script runs the check again** and reads the state file before it starts the next unit. Exit code 0 is not proof of finished work.
- **The JSON has two forms.** Usually it is one object. With the setting `"verbose": true` it is a list of events, and the result is the last one. We saw this in version 2.1.355.
- Read `is_error` in the result, not `subtype`, which can say `success` after a rate limit.
- `< /dev/null` gives an empty input. Without it, `claude -p` can swallow the list that a shell loop is reading.
- Background agents are stopped after 10 idle minutes. `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` removes this limit.
- A command has 2 minutes by default. For a slow test suite, raise `BASH_DEFAULT_TIMEOUT_MS`. If not, the run can end before the tests do.
- `--json-schema` returns a checked structure in `structured_output`.
- **`--max-budget-usd` limits one call, not the session.** After `--resume`, the count starts again. To limit the whole session, give each call the limit minus the last `total_cost_usd`. Tested in version 2.1.356.
- **`--setting-sources project` does not leave out every personal file.** If the project is inside your home folder, `~/.claude/rules/` is still loaded. A project outside it, or the setting `claudeMdExcludes`, prevents this. Tested on Windows, version 2.1.356.
- Project hooks and MCP servers run even in a folder that you never trusted. `--bare` skips them, but also skips `CLAUDE.md`, skills and subagents, and needs an API key instead of the subscription login.

More: [continuation](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/continuation.md), [built-in mechanisms](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/claude-code-mechanisms.md#continuing-the-work).

## Verification

| Level | Use | Watch out for |
|---|---|---|
| Script check at the end of a turn | `Stop` hook. Exit code 2 sends Claude back to work | It gives up after 8 blocks in a row without a tool call. A loop of edits has no limit, so add a counter. After 600 seconds a hook times out and does not block |
| The same for a worker | `SubagentStop` hook | The same limits |
| Independent review | A reviewer subagent with your own brief, or `/code-review` | Give it the plan. Ask for proven errors, not for style |

**A read-only reviewer** has `tools: Read, Grep, Glob` in its definition. If it also has Bash to run checks, it can change files. Then compare `git status` before and after, or let a script run the checks and give the results to the reviewer.

More: [verification](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/verification.md), [built-in mechanisms](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/claude-code-mechanisms.md#verifying).

## Parallel work

- `claude --worktree <name>` starts a session in its own worktree. `isolation: worktree` does the same for a subagent.
- **New worktrees start from the default branch of the remote,** not from your work. For units that build on your branch, commit first and set:

  ```json
  { "worktree": { "baseRef": "head" } }
  ```

- Files ignored by Git, such as `.env`, are not copied, and you can lose them when the worktree is removed. A `.worktreeinclude` file lists those to copy.
- A worktree separates files. Commands can still write outside it.
- Background sessions can commit and push their branch without asking. If you do not want this, say in `CLAUDE.md` or in the task that you handle Git yourself, and block the push with a permission rule.
- Agent teams are experimental and cannot be restored on resume. The method does not use them.

More: [parallel work](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/parallel-work.md), [built-in mechanisms](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/claude-code-mechanisms.md#parallel-work).

## Windows, Linux and WSL

The general rules are in [several systems on one computer](../method/several-systems.md). For Claude Code:

- Windows and WSL have two installations, each with its own `~/.claude`: settings, skills, login, transcripts and version.
- Put what a project needs in the project: `CLAUDE.md` or `AGENTS.md`, `.claude/skills/`, `.claude/agents/` and `.claude/settings.json`. Then both systems have it after a `git pull`.
- `claude --resume` does not find a session of the other system. Continue from the files.
- Do not use a worktree of `claude --worktree` from the other system.
- A hook or status line in shared settings must run on both systems. If it cannot, put it in the `~/.claude/settings.json` of each one.

More: [Windows and WSL](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/windows-and-wsl.md).

## Unattended runs

Complete the [checklist](../method/unattended-runs.md#checklist-before-the-start) first.

| Need | Use |
|---|---|
| No waiting for a person | `--permission-prompts none` with `-p`, or `permissions.denyInsteadOfPrompting` for all sessions |
| Only approved tools | `--permission-mode dontAsk` with allow rules |
| Automatic check of actions | `--permission-mode auto`. It lowers risk and does not replace a boundary |
| Limits | `--max-turns` and `--max-budget-usd`, only with `-p`. Spending can pass the budget. There is no option for total time: use an outer timer |
| Usage limit | An interactive session on a subscription waits and continues, up to three times in a row. If the computer slept while the limit was reset, a person may have to press Enter. For scripts, `CLAUDE_CODE_RETRY_WATCHDOG=1` keeps trying, and `CLAUDE_CODE_RETRY_WATCHDOG_MAX_WAIT_MS` limits the wait |

- **Build the list of allowed commands from real use.** In an attended trial, "Yes, and don't ask again" saves the rule in `.claude/settings.local.json`. Review the list before the run.
- **Deny wins over allow,** also when the allow rule is more exact. A deny rule can be avoided with another form of the same command, so protect the branch on the server too.
- **On native Windows there is no sandbox for commands.** Use a container, a virtual machine, WSL2 with the sandbox runtime, or a cloud session. WSL2 alone can still reach the Windows drives.
- **The sandbox can fail open.** Set `sandbox.failIfUnavailable` to `true` and `sandbox.allowUnsandboxedCommands` to `false`.
- Answer the questions about folder trust and MCP servers before you leave.

### Where the session runs

| Place | Start | Needs | Watch out for |
|---|---|---|---|
| This computer, without a terminal | `claude --bg "<task>"`, then `claude agents` | The computer on. It continues after sleep, not after a shutdown | It can push its branch without asking |
| Cloud | `claude --cloud "<task>"` | A Claude subscription and a pushed branch | Your personal `~/.claude/` files are not there. Files that are not pushed can be lost |
| This computer, guided from a phone or browser | `claude remote-control` | The computer on, and a claude.ai login | It moves the screen, not the work |

More: [unattended runs](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/unattended-runs.md), [built-in mechanisms](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/claude-code-mechanisms.md).

## State and recovery

| After | What to do |
|---|---|
| A closed or crashed session | `claude --continue`, or `claude --resume <id or name>`. Then check the files against the conversation |
| A stopped worker | Ask Claude to resume it by name or ID, in the **same** session. After a restart, prefer the ID |
| A restart of the computer | Background sessions stop. Open them again to continue |
| An unwanted change | Git. `/rewind` misses files changed by shell commands and most changes by subagents |

- Transcripts are deleted after 30 days by default. They are not a store for decisions.
- Do not open one session in two terminals: messages can be lost.
- With layers of coordinators, the report of a worker may not reach the middle one. Open bug reports describe this, and no clear fix was found. Follow [the rules for layers](../method/state-and-recovery.md#coordinators-in-layers).

More: [state and recovery](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/state-and-recovery.md).

## Other models and providers

**Roles.** Choose a model with `model` in the subagent file. `CLAUDE_CODE_SUBAGENT_MODEL` sets a default for subagents without a choice, except Explore and Plan.

**Another provider** can be reached through a gateway, but Anthropic does not support models other than Claude. Keep the settings in one file for that launcher and start with `claude --settings <file>`. Never commit the credential.

| Setting | Note |
|---|---|
| `ANTHROPIC_BASE_URL` **and** `ANTHROPIC_AUTH_TOKEN` | Always set both. With only the address, a saved claude.ai login stays the active credential for it |
| `ANTHROPIC_DEFAULT_OPUS_MODEL`, and the same for `SONNET`, `HAIKU`, `FABLE` | The model behind each short name. The `HAIKU` one also judges `/goal` |
| `CLAUDE_CODE_MAX_CONTEXT_TOKENS` | The real window. An unknown model is assumed to have 1M tokens |
| `CLAUDE_CODE_AUTO_COMPACT_WINDOW` | Earlier compaction |

Auto mode lists only Claude models. Do not plan an unattended run on it with another model. Prompt caching depends on the gateway.

More: [model choice and gateways](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/model-choice-and-gateways.md).

## Measuring

| Number | Where | Trap |
|---|---|---|
| Cost of a scripted run | `total_cost_usd` and `modelUsage` in the JSON result | They include subagents, but `usage` does not. A resumed session gives its whole total again: do not add the results |
| Cost of an interactive session | `/usage` | The cache line covers only the main conversation |
| Cost by model and agent, active time | OpenTelemetry export | `total_tokens` of a subagent event covers only its last request |
| Live cost, time and share of limits | Status line | Token fields show the current context, not a sum. `/clear` resets the cost |

- [`measure_runs.py`](../../scripts/measure_runs.py) counts tokens by role and model, active time and compactions of past sessions. It reads transcripts, so it stops if their format has changed:

  ```shell
  python <path to this skill>/scripts/measure_runs.py ~/.claude/projects/<project folder> --since 2026-01-31T09:00 --until 2026-01-31T18:00
  ```

  The name of the folder is the path of your project with `-` in the place of `/`, `\`, `:` and other special characters: `D:\work\app` becomes `D--work-app`. If you are not sure, list `~/.claude/projects/`.

  If you used the project from Windows and from WSL, give both folders. From WSL, the Windows one is under `/mnt/c/Users/<name>/.claude/projects/`.

- Amounts are estimates at list price, not the bill of a subscription.
- The transcript format is internal and can change in each version. One answer can fill several lines with the same message ID, so count each ID once.
- Usage counts half on eligible plans from 21 December 2026 to 3 January 2027. Do not compare shares of a limit across those dates.

More: [measuring runs](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/measuring-runs.md).

## Combinations to avoid

| Combination | Problem |
|---|---|
| `/goal` and `/clear` | The goal disappears |
| Default worktrees and dependent units | The agent does not see the earlier units |
| `claude -p` and long background agents | They are stopped after 10 idle minutes |
| Subagents and `/rewind` as the way back | Many changes stay |
| A fork as a worker | It starts with the whole conversation |
| A slow test suite in a `Stop` hook | The hook times out and the turn ends |
| A small compaction window and long instruction files | The context can be full again at once |
