# How should the state of long work be written to disk, so that an agent can continue from it after an interruption or a compaction?

Researched: 2026-12-29

A research agent wrote the first text from the sources, most of them through a model. Two other agents then read every source again as raw text on 2026-12-29. No number was wrong. The claims that said more than their source are corrected in this note.

## Short answer

Write a short, structured note and overwrite it after each unit; let Git stay the append-only record. The best-supported fields are: the exact next action; rules kept whole; decisions with reasons; open questions marked open and unproven claims marked as claims; the check command with its result and the commit; links to the files and tests touched. A stale note does measurable harm; one sentence giving the code and the checks priority reverses most of it. The agent under fixed rules and a script deriving fields from Git and check output have both produced good notes; no study compares them, overwrite against an append-only log, or Markdown against structured data. In Claude Code, text put back by a hook must stay under 10,000 characters, or only a path and a preview arrive.

## Findings

### 1. Content: which fields help

- **The exact next action and the state of the work.** A trained working-state summary keeps "established findings, relevant code and workspace state, and remaining actions"; omissions of the next action fell from 8.2% to 2.2%, for a gain of 9.2 points on SWE-bench Verified [S2]. In handoff experiments the largest gain came right after a first failed edit: up to +19.4 points. Of the handoffs that needed completion, successors without a note solved 13.6 to 23.6% [S1].
- **Rules and constraints, kept whole.** Summaries kept only 17% of constraints added during a session; rules about how to work were lost most; even the best compactor lost about two thirds [S6]. A registry that stores each constraint as one sentence with an evidence quote kept 90.3 to 95.1% of them; compliance reached 93.4 to 96.3% [S6]. The support for text kept word for word comes from another study, named in section 2 [S3].
- **Open questions marked open; settled doubts marked settled.** In a pre-registered experiment, 65 of 101 failed runs adopted a doubt the earlier agent had already resolved; in 26 of 35 runs the summary stated the wrong conclusion outright [S3]. Marking carried claims as unverified changed behaviour: with it, 8 of 37 recovery calls asked about the design or about earlier decisions; without it, none did [S3].
- **The exact check command, its result and the commit.** In handoff experiments these fields came from logs, and the clearest failure was a note whose validation status was unclear [S1]. One design labels each handoff: needs completion, already solved, or broken [S1].
Memory records rose from 44.2 to 56.6% when links to the current repository state were added; the same history stored flat scored 32.1%, below the plain harness at 35.4%. This was measured on one benchmark, DeepSWE; on a second one the effect was much smaller [S5].
- No study removes a single field at a time; each result changed several things at once [S1][S2][S4][S5].

**Strength:** moderate.

### 2. Form

- **Some structure helps; the exact schema is not settled.** Storing history flat scored below a plain harness; with execution order and repository links it reached 56.6% [S5]. But in handoff tests "no single handoff view dominates": the raw trace solved one task alone and a structured note another, and a free summary never solved a task alone [S1]. A free-text summary also works when a model is trained to write it [S2]. A harness-neutral method cannot rely on training, so fixed fields are the safer choice (inference).
- **Markdown or structured data:** no good evidence found. The studies that report numbers used files that end in `.md` and in `.json` [S4], or text in the context [S1][S2]; none compares the two; a design paper projects one log into Markdown views and a JSON task list [S9].
- **One overwritten file or an append-only log:** no good evidence found; no study compares them on the same task. The methods with numbers combine both: a record that "once sealed" "is never modified" (an event log; traces that later traces supersede) plus a current-state view that is built again (a task-state file; a brief derived by fixed rules) [S4][S5]. Git can be the log here (inference).
- **Order of fields inside the file:** no good evidence found. The one placement result is about the conversation, not the file: restating a constraint in the first turn after a compaction cut violations from 30% to 13% [S6].
- **Anchors a script can check.** The strongest handoff design filled deterministic fields (changed files, latest validation command and evidence, state label) from checkpoint metadata, not from a model's memory [S1]. Notes tied to a commit were not studied.
- **The moment of writing.** Constraints registered at each turn survived; fixed rules that ask for an update after every three edits or three test runs produced gains [S4][S6]; sealing a record when a unit completes is the other anchor [S5]. When to write mattered: compaction based on task progress scored 9.2 points above the base model in the same context window. A larger gap of 10.8 points mixes the trigger with a different context window [S2]. Vendor practice: update the plan "at every stopping point" [S13]. Re-inserting the plan into the context every five steps raised success for every model and compliance for one of them, but a bad plan hurt more than no plan [S7].
- **Keep the request and the conclusions verbatim.** A compactor that keeps every user message and all agent prose verbatim, and drops tool outputs, beat the harness summaries: 24 of 35 against 13 of 35 runs kept the right direction [S3]. Both it and the trained summary keep the original task text [S2][S3].

**Strength:** moderate.

### 3. Staleness

- The harm is measured. In 40 small Python projects whose instruction file contradicted the code, agents followed the stale file in 90.1% of choices over 320 runs with Claude Code and Codex CLI, naming the conflict in 79 of 80 runs and still obeying it [S8].
- The best-supported limit is one sentence giving existing code precedence: code-following rose from 4.2% to 91.4% [S8]. The state template here already carries such a sentence.
- A second mechanism is checking the note before trusting it. One memory design validates each record against the current repository before reuse; it was not tested alone [S5]. Runs that restated an earlier claim and re-read the code kept direction in 86% of cases, against 44% for the others [S3].
- Vendors add audits: a command that finds dead references and contradicting files, with advice to review periodically [S10]; rebuilding the instruction chain at every start [S12]. Supersession records (a new entry marks an old one outdated, instead of editing it) are plausible but untested for notes (inference) [S5].

**Strength:** strong for the harm and the precedence sentence; weak to inference for the rest.

### 4. Who writes

A harness where the working agent writes four records itself, with a reminder to update them after every three edits and every three test runs, raised the bug-fix rate from 35.1% to 39.5% on 37 chains of related bugs. The number of runs for each condition is not stated. Regressions in earlier behaviour rose from 16 to 23 [S4].
- **A script or a predecessor model derives it.** In handoff experiments the successor never wrote its own note: script-filled fields came from checkpoint metadata, and a predecessor model wrote the prose from the event log [S1].
- **A script alone.** One design captures turns with hooks into an append-only log and derives all views deterministically: "mechanical capture does not require LLM inference". Its only evaluation is the author's own case study of 570 events, no benchmark [S9].
- No study compares agent-written against script-derived notes on the same task. The rise in regressions with agent-maintained state hints that such notes can add noise (inference) [S4].

**Strength:** moderate.

### 5. Size and cost

- Handoff notes raised the first prompt from 7,200 characters (repository only) to about 10,000, against 87,000 for the raw trace; downstream prompt tokens still fell by 42 to 63% [S1].
- In Claude Code, hook text over 10,000 characters is saved to a file and replaced by the path plus a 2,000-character preview, and Claude is not asked to read that file; anything essential must stay under the cap [S11]. This bounds what a compaction hook can put back.
- Anthropic advises under 200 lines per instruction file: longer files "consume more context and reduce adherence"; its memory index loads only to 200 lines or 25 KB [S10]. Codex stops adding instruction files at a combined 32 KiB by default [S12].
- The overhead of agent-maintained state was moderate: 25,600 against 33,100 tokens per task [S4].
- Against short notes, one vendor guide argues for long, self-contained plans: "do not leave out details that could be crucial to a future implementation" [S13]. No study measures an optimal size.

**Strength:** moderate for the measured sizes; vendor claims for the caps.

### 6. Vendor guidance on durable files

- **Anthropic (CLAUDE.md and auto memory).** Instruction files "aren't enforced configuration"; to block an action, use a hook [S10]. For the agent's own notes it names "ongoing work, deadlines, and decisions that Claude can't derive from the code or git history" [S10]. If two instructions contradict each other, the model "may pick one arbitrarily" [S10]. Auto memory keeps a one-line index, details in topic files [S10].
- **OpenAI (AGENTS.md).** Working agreements and test commands in; a rule for code review leaves lint to CI, while the sample file asks to run the linter before a pull request; repository-wide rules at the root, service-specific ones in nested files; an empty file is ignored [S12].
- **OpenAI (ExecPlans).** One living plan document that a stateless agent or a novice must be able to follow. Four sections "must be kept up to date as work proceeds": Progress, Surprises & Discoveries, Decision Log, Outcomes & Retrospective. "It should always be possible to restart from _only_ the ExecPlan"; knowledge must be embedded, not pointed to; steps must be safe to rerun [S13].
- **GitHub (Copilot coding agent).** Custom instruction files should hold "how to build and test it, and any coding standards"; AGENTS.md among the accepted names; no size or staleness advice there [S14].
- **Google (GEMINI.md).** A hierarchy of global, workspace and just-in-time per-directory files, sent with every prompt; @ imports; no size advice there [S15].

**Strength:** vendor claims.

## What this means for the method

- The current templates already carry the best-supported fields: exact next step, decisions with reasons, open questions, check command with result and commit, failed attempts [S1][S2][S4]. Keep them.
- Two additions are supported. Keep the rules and limits of the run whole in the run brief, and put the messages of the user back word for word after a compaction: a compactor that keeps them beat the summary of the harness [S3]. Mark each open question and each claim carried from an earlier session as open or unproven, because erased resolution turns into false facts [S3].
- The overwrite design survives: the measured methods pair a rewritten current-state view with an append-only record; Git is that record here. Do not add a second log file on this evidence [S4][S5].
- Size: keep the reinjected text below 10,000 characters, so the hook cap never hides part of it [S11]. The current state file sits far below this.
- Who writes: the evidence does not decide. A script that derives the check anchors (commit, command, result) from Git and the check output fits the wish for determinism and matches the strongest handoff design [S1]; the winning harness let the agent write the rest [S4].
- The restart test of the method matches the vendor bar: a stateless reader with only the files must be able to continue [S13].

## Disagreements and limits

- Brevity against self-containment: Anthropic's caps and the hook limit push for short files [S10][S11]; OpenAI's plan guide argues the opposite [S13]. No study measures an optimum.
- Failed attempts: the trained summary drops them as stale detail [S2]; the harness with records keeps guidance about procedures that fail repeatedly [S4]. For work that stops and resumes, a failed attempt that constrains the next step is state, not noise (inference).
- Free text can match structure when a model is trained to write it [S2]; an untrained agent needs fields.
- Almost all studies test their authors' own tool on single-issue benchmarks, not long approved plans in existing code bases. Most are preprints. The compaction experiment rests on one task, with many runs and pre-registration [S3]. The hook cap belongs to Claude Code; other harnesses differ [S11].

## To test ourselves

1. Continue from a state file with and without the exact check command and its result. Count wrong continuations.
2. Put the state summary back after a compaction, once under and once over 10,000 characters. Check what arrives.
3. Plant a resolved doubt and an open question in the state file. After a compaction, count how often the agent treats them wrong, with and without marking claims as unproven.
4. Compare an agent-written state update against a script-derived one from Git and the check output, on the same unit.
5. Measure how long an agent follows a state file after the code has moved past it, with and without the code-priority sentence.

## Sources

| ID | Source | Date or version | How it was read | Who wrote it, and what they own |
|---|---|---|---|---|
| S1 | [Handoff Debt](https://arxiv.org/abs/2606.02875) | v2, Aug 2026 | HTML, read again as raw text by a second agent | Independent and university researchers |
| S2 | [AutoCompact](https://arxiv.org/abs/2610.02163) | v1, Oct 2026 | HTML, read again as raw text by a second agent | University researchers; own trained method |
| S3 | [Wait... what was I doing?](https://arxiv.org/abs/2611.38421) | v2, Nov 2026 | HTML, read again as raw text by a second agent | University lab; own compactor for the Pi harness |
| S4 | [StateHarness](https://arxiv.org/abs/2610.17616) | v1, Oct 2026 | HTML, read again as raw text by a second agent | University researchers; own harness |
| S5 | [MemTrace](https://arxiv.org/abs/2610.04838) | v3, Oct 2026 | HTML, read again as raw text by a second agent | University lab and a company; own memory system |
| S6 | [Lost in Context Compaction](https://arxiv.org/abs/2608.11242) | v2, Jul 2026 | HTML, read again as raw text by a second agent | University and IBM researchers; own fix |
| S7 | [From Plan to Action](https://arxiv.org/abs/2604.12147) | v3, Aug 2026 | HTML, read again as raw text by a second agent | University and IBM researchers |
| S8 | [Stale Instruction Files Override the Code](https://arxiv.org/abs/2610.30571) | v1, Oct 2026 | Read again as raw text by a second agent | Two independent authors |
| S9 | [ESAA-Conversational](https://arxiv.org/abs/2606.23752) | v1, Jun 2026 | Read again as raw text by a second agent | One author; design paper |
| S10 | [Claude Code: memory](https://code.claude.com/docs/en/memory.md) | Live page, 2026-12-29 | Raw text, saved and searched, and read again by a second agent | Anthropic. Sells Claude Code |
| S11 | [Claude Code: hooks reference](https://code.claude.com/docs/en/hooks.md) | Live page, 2026-12-29 | Raw text; the passage on the cap of 10,000 characters was read here | Anthropic. Sells Claude Code |
| S12 | [Codex: AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | Live page, 2026-12-29 | HTML, read again as raw text by a second agent | OpenAI. Sells Codex |
| S13 | [Codex ExecPlans](https://raw.githubusercontent.com/openai/openai-cookbook/c57984af4a98bdca7fc46ac461f32e184ee98ad9/articles/codex_exec_plans.md) | Archived commit, 2026 | Raw text, read again by a second agent | OpenAI. Sells Codex |
| S14 | [Copilot coding agent: best practices](https://docs.github.com/copilot/how-tos/agents/copilot-coding-agent/best-practices-for-using-copilot-to-work-on-tasks) | Live page, 2026-12-29 | HTML, read again as raw text by a second agent | GitHub and Microsoft. Sell Copilot |
| S15 | [Gemini CLI: GEMINI.md files](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/gemini-md.md) | Main branch, 2026-12-29 | Raw text, read again by a second agent | Google. Maintains Gemini CLI |

## Not verified

- Appendices of the compaction-experiment and constraint papers; tail of the hooks reference: not read. StateHarness does not state its runs per condition in the part read.
- The ExecPlans article is retired from the active cookbook tree; it was read at the archived commit that the repository itself names as the historical snapshot. Its current home in the vendor docs was not found.
- The Gemini CLI memory page, and whether it compacts by itself: not read.
- Two papers were read at abstract level only: the stale-file study and the design paper.
