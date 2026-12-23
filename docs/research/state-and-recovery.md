# Where should each piece of information live during a long run, and how does the work recover after an interruption?

Researched: 2026-12-22

## Short answer

Give each fact one home on disk, and let other places point to it. Git holds the code, one plan file holds units and status, and a rule file loaded at every start holds standing rules. Recover by comparing plan and git and running the check again, not by trusting the last message. Confidence is high for what Claude Code documents as surviving, moderate for the harm of stale instructions, and low for the exact set of files: no study found compares state layouts on long changes to old code. Nested coordinators look weakest for recovery: their completion messages have open bug reports.

## Findings

### 1. A stale written fact can be worse than no fact (moderate to strong)

- In 40 small Python projects, the instruction file contradicted the code. Agents followed the stale file in 90.1% of choices. Claude Code named the conflict in 79 of 80 runs and still followed the file. One sentence giving existing code precedence raised code-following choices from 4.2% to 91.4% (320 runs; Sonnet 5.5, GPT-6 Sol) [S1].
- Another study found 100% good decisions with a correct standard, 33% with none, 0% with a stale one [S2].
- A checker flagged stale code references in 23% of 356 repositories with agent instruction files; 36% of a checked sample were false or unclear [S3].
- In long task streams, agents reused outdated memory notes unchecked [S4].

Applying this to plan status is inference.

### 2. Evidence on long or duplicated instruction files is mixed

- Instruction files did not significantly change success, but generated ones raised cost by 20 to 23% [S5]. A smaller ablation agrees on correctness [S6]. A third study found 29% lower median runtime [S7].
- **Against the usual advice:** over 1,650 Claude Code sessions, file size (25 to 500 lines) and contradictions had no detectable effect on following one trivial rule [S8]. The vendor advises under 200 lines and warns that Claude may pick arbitrarily between contradicting instructions [S9].

So staleness is the best argument for "one home" (inference).

### 3. Explicit state helps; a raw log may not (moderate, authors' own tools)

- When requirements appeared step by step, an external record of decisions recovered 90% of the lost faithfulness on Claude Code (20 research papers, not old code) [S10].
- Recording the current problem, decisions and open work raised a bug-fix rate from 35.1% to 39.5%, but regressions rose from 16 to 23 [S11].
- On one benchmark, stored history without structure scored below the plain harness (32.1% against 35.4%); with order and repository links it reached 56.6% [S12].
- Repeating the plan every five steps improved success; a poor plan was worse than none [S13].

OpenAI's plan template is one living file with progress and decisions, from which work can restart [S14] (vendor practice).

### 4. Recovery needs both files and conversation (moderate to strong)

- After an injected crash, restoring only the chat gave 9% correct results on SWE-bench; chat plus files gave 100%. On terminal tasks that need running processes, chat plus files gave only 28 to 42% [S15].
- Agents restarted without history finished 78% and 95% of tasks on two non-coding benchmarks. On the first, every failure came from information lost with the dialogue. One small model; local-file work was not tested [S16].

So save both code and conversation decisions (inference).

### 5. What survives in Claude Code (documented behaviour)

| What stops | Survives | Lost or uncertain |
|---|---|---|
| Main session | Transcript; `--resume` restores conversation, model and active goal [S17] | Background commands. An unfinished subagent appears as a note [S17] |
| Background subagent | Its transcript; resumable with full history in the **same** session [S18] | Transcripts are deleted after 30 days by default [S18] |
| Middle agent of a nested tree | In `-p` and the SDK, a background child can outlast it and report to the main conversation [S18] | See finding 6 |
| Worktree (separate checkout) | Kept if it has changed or untracked files, or new commits [S19] | Files ignored by git do not count as work [S19] |

**Name or ID.** Claude resumes a subagent by sending it a message. After a restart, names given since the last compaction still work; for older names use the ID, found in the `agent-{id}.meta.json` files. A subagent the user stopped refuses Claude's messages until the user resumes it [S18].

**Two terminals** on one session write to one transcript, and messages can go missing [S17].

**`SessionStart` with matcher `compact`:** yes, it runs after every compaction, and its output joins the new context [S20][S21]. A script that reads the plan gives fresh text; a fixed `echo` repeats old text. Above 10,000 characters, Claude gets only a file path and a short preview [S20]. The changelog implies that it also runs when a subagent compacts, with `agent_id` since 2.1.323 [S22].

### 6. Nested coordinators: known weak points

- **Lost wake-ups.** In an interactive terminal, a subagent should wait for its background children [S18]. An open issue reports that a child's result can reach the main session while the middle agent stays idle. Maintainers' tests on 2.1.233 disagreed; users report it up to 2.1.318 [S23]. Another open issue shows a middle agent delivering its only report while children still run [S24]. We found no clear fix up to 2.1.355; frequency is unknown.
- **Lost detail.** Anthropic describes a "game of telephone" through a lead agent. Its remedy: store the output and pass a reference [S25]. We found no measure of loss per layer.
- **Spreading errors.** Unchecked parallel agents amplified errors 17.2 times, against 4.4 with a central checking step. One layer only [S26].

**Remedies:** prefer two levels; `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` blocks nesting [S18]. Otherwise, let the middle agent wait in the foreground where possible; one user report says this works in `-p` [S23]. Each worker writes a result file before it reports, and the parent checks files and git (inference).

### 7. Which classic recovery ideas fit

| Idea | Source | For one developer (inference) |
|---|---|---|
| Checkpoint | Recorded steps are not run again on replay [S27] | **Use:** one commit per verified unit |
| Idempotent step (safe to repeat) | Unreported work is retried, so steps should be idempotent [S27] | **Use:** check first, then act. Agents may phrase a retry differently and defeat duplicate detection [S28], so keep deployments and migrations under human control |
| Explicit states | Pending, in progress, completed [S29] | **Use,** plus "blocked". "Done" needs a check result |
| Append-only log | State can be rebuilt from events [S30] | **Git is enough,** plus short decision entries |
| Lock with expiry (lease) | Frees a dead client's lock, but a paused client may still write [S31] | **Only with several writers,** for example lock files in git [S32] |
| Fencing tokens, workflow engine | Tokens block late writes [S31] | **Too much** |

### 8. Work that appears during the run

No good evidence was found on when scope growth should stop an agent. Removing the statement of allowed scope raised out-of-scope actions in Claude Code from 0% to 17.1% [S33]. The Scrum Guide lets the plan change, but not in ways that endanger the goal; scope is renegotiated with the product owner [S34].

A possible rule (inference):

- **Add a unit and continue** if an approved requirement needs it, it stays inside approved files and interfaces, and it has its own check. Record why.
- **Note it and leave it** if it is only nice to have.
- **Stop and ask** if it changes a requirement, public interface, data format, dependency or security rule, invalidates finished units, or passes a growth limit agreed at the start.

## What this means for choosing a run shape

All of this is inference.

| Information | One home |
|---|---|
| Requirements | Approved spec; changed only with the user |
| Units, dependencies, status | Plan file, with one writer |
| Current position | Not stored: first unit not done, plus `git status` |
| Decisions, open questions | Two short lists in the plan file |
| Events | Git history |
| Check results | Command, result and commit, beside the unit |
| Standing rules | Instruction file loaded at start |
| Hand-over | Short note, replaced each time |

**Smallest sufficient set**

- **One session:** plan file and commits.
- **Chain of sessions:** also a rule file and a hand-over note with only what plan and git cannot show: failed attempts, warnings, next step. See [continuation](continuation.md).
- **Coordinator:** also one result file per worker, and the agent ID, branch and worktree of each running unit. Workers never edit the plan.

**Recovery routine**

1. Read plan, note, `git log`, `git status` and `git worktree list`.
2. Look for workers still running. Never start a second writer.
3. Run the check of each unit "in progress". Pass: commit, mark done. Fail: continue from the changes, or set them aside and restart the unit.
4. If plan and git disagree, trust code and checks for what *exists*, and the spec for what *should* exist.

## Disagreements and limits

- S15 and S16 differ on whether a conversation is enough, because work lives in local files in one and outside services in the other.
- A restart without history sometimes rescued a failing run [S16].
- Most sources are recent preprints; several test their authors' own tool.

## To test ourselves

1. Kill the main session mid-unit on Windows. Can its subagent be resumed by name and by ID?
2. On 2.1.355, does a middle agent wake when its worker ends, with and without auto mode?
3. Compact twice and change the plan in between. Is the hook text new both times?

## Sources

All read on 2026-12-22. "Raw text" means downloaded and searched, with relevant parts read.

| ID | Source and link | Date or version | How read | Type |
|---|---|---|---|---|
| S1 | [Stale Instruction Files Override the Code](https://arxiv.org/abs/2610.30571) | v1, Oct 2026 | Raw text | Preprint |
| S2 | [The Working Set of a Coding Agent](https://arxiv.org/abs/2608.16630) | v1, Aug 2026 | Raw text | Preprint |
| S3 | [Context Rot in AI-Assisted Software Development](https://arxiv.org/abs/2606.09090) | v1, Jun 2026 | Raw text | Preprint, preliminary |
| S4 | [DejaVuBench](https://arxiv.org/abs/2612.10884) | v1, Dec 2026 | Raw text | Preprint, own benchmark |
| S5 | [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) | v3, Sep 2026; older models | Raw text | Preprint |
| S6 | [Do Context Files Help Coding Agents?](https://arxiv.org/abs/2607.27250) | v1, Jul 2026 | Raw text | Preprint, one author, 17 tasks |
| S7 | [On the Impact of AGENTS.md Files](https://arxiv.org/abs/2601.20404) | v2, Mar 2026 | Raw text | Workshop paper, 124 pull requests |
| S8 | [Instruction Adherence in Configuration Files](https://arxiv.org/abs/2605.10039) | May 2026; mainly Sonnet 4.6 | Raw text, abstract only | Preprint, one author |
| S9 | [Claude Code: memory](https://code.claude.com/docs/en/memory.md) | Live page | Raw text | Documentation, vendor advice |
| S10 | [When the Specification Emerges](https://arxiv.org/abs/2603.17104) | v1, Mar 2026 | Raw text | Preprint, own tool |
| S11 | [StateHarness](https://arxiv.org/abs/2610.17616) | v1, Oct 2026 | Raw text | Preprint, own tool |
| S12 | [MemTrace](https://arxiv.org/abs/2610.04838) | v3, Oct 2026 | Raw text | Preprint, own tool |
| S13 | [From Plan to Action](https://arxiv.org/abs/2604.12147) | v3, Aug 2026 | Raw text | Preprint, SWE-agent |
| S14 | [OpenAI cookbook: ExecPlans](https://raw.githubusercontent.com/openai/openai-cookbook/main/articles/codex_exec_plans.md) | Main branch | Raw text | Vendor practice |
| S15 | [Crab](https://arxiv.org/abs/2604.28138) | v1, Apr 2026 | Raw text | Preprint, own tool |
| S16 | [Session State Recovery for Crashed LLM Agents](https://arxiv.org/abs/2612.00477) | v1, Nov 2026; Gemma 4 26B | Raw text | Preprint, IBM |
| S17 | [Claude Code: sessions](https://code.claude.com/docs/en/sessions.md) | Live page | Raw text | Documentation |
| S18 | [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents.md) | Live page | Raw text | Documentation |
| S19 | [Claude Code: worktrees](https://code.claude.com/docs/en/worktrees.md) | Live page | Raw text | Documentation |
| S20 | [Claude Code: hooks reference](https://code.claude.com/docs/en/hooks.md) and [guide](https://code.claude.com/docs/en/hooks-guide.md) | Live pages | Raw text | Documentation |
| S21 | [Claude Code: context window](https://code.claude.com/docs/en/context-window.md) | Live page | Raw text | Documentation |
| S22 | [Claude Code: changelog](https://code.claude.com/docs/en/changelog.md) | Up to 2.1.355 | Raw text, searched | Release notes |
| S23 | [Issue 75043](https://github.com/anthropics/claude-code/issues/75043) | Open; last report Nov 2026 | Raw text, comments partly | Bug report with maintainer replies |
| S24 | [Issue 103605](https://github.com/anthropics/claude-code/issues/103605) | Open, Oct 2026 | Raw text, parts | User bug report |
| S25 | [Anthropic: multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) | Jun 2025 | Raw text, parts | Vendor post |
| S26 | [Towards a Science of Scaling Agent Systems](https://arxiv.org/abs/2512.08296) | v3, Apr 2026 | Raw text, parts | Preprint, not mainly coding |
| S27 | [Temporal: activity definition](https://docs.temporal.io/activity-definition) | Live page | Raw text, parts | Vendor documentation |
| S28 | [ACRFence](https://arxiv.org/abs/2603.20625) | v1, Mar 2026 | Raw text, parts | Preprint, proof of concept |
| S29 | [Claude Code: agent teams](https://code.claude.com/docs/en/agent-teams.md) | Live page | Raw text, parts | Documentation |
| S30 | [Fowler: Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html) | Live page | Raw text, parts | Author's original article |
| S31 | [Kleppmann: How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) | 2016 | Raw text, parts | Expert article |
| S32 | [Anthropic: Building a C compiler](https://www.anthropic.com/engineering/building-c-compiler) | Feb 2026 | Raw text, parts | Vendor post |
| S33 | [Overeager Coding Agents](https://arxiv.org/abs/2605.18583) | v1, May 2026 | Raw text, parts | Preprint, own benchmark |
| S34 | [The Scrum Guide](https://scrumguides.org/scrum-guide.html) | Nov 2020 | Raw text, parts | Official guide |

## Not verified

- **Unreadable:** Gray and Cheriton, *Leases* (1989; connection failed); [Helland, *Idempotence Is Not a Medical Condition*](https://queue.acm.org/detail.cfm?id=2187821) (403).
- **Abstract only, not used:** Resume Contract (arXiv 2608.03836), StateMemBench (2608.19652).
- **Not opened:** LongHorizon-Harness (2608.01964), "Lost In Delegation" (NeurIPS 2026).
- **Not documented in the pages read:** what happens to a nested child when the user stops the middle agent.
