# How well does putting state back after a compaction work, compared with a plain summary and with a new context that reads files?

Researched: 2026-12-29

No study measures the exact mechanism in question: a script reads the conversation before a compaction and puts text back after it. The nearest results all point the same way. Most sources are recent preprints, and several authors test their own tool. A research agent read the sources and extracted the numbers. A second agent read all of them again as raw text on 2026-12-29. No number was wrong. The places where a claim said more than its source are corrected in this note.

## Short answer

A plain summary drops what is hardest to recover: rules and limits. Putting the lost content back into the new context is the best-supported remedy (moderate). Writing the state to a file, without putting it back, did not beat a plain summary (moderate, one study). A new context that reads the files gives the same result as a carried conversation on chains of dependent fixes (strong). Errors left in the code decide more than any choice of context (strong).

## Findings

### 1. What a summary loses (strong, measured)

- In 44 real sessions with 269 constraints, a summary dropped 19% of them. It lost 6.2% of the feature requirements, 35.9% of the process instructions and 36.8% of the excluded scope. These sessions ran in Claude Code [S1].
- Constraints added during a session survived even worse: compactors kept 17% on average [S2].
- With summaries cut to 10% of the original length on 200 tasks, 96 of them from SWE-bench, tasks that were solved before the compaction were solved 56.7% of the time after it. That is a mean over 12 compaction models, and 104 of the 200 tasks are not coding [S3].
- A summary can turn an open question into a false conclusion. In one repeated case, the agent kept its first direction in 13 of 35 runs with a default compaction, and in 15 of 15 without. That second group ran with a larger window. One case and one local model [S4].

### 2. What happens when the lost content is put back (moderate)

- The same study stored each constraint and put it back into the compacted context. The constraints were kept in more than 90% of the cases, and compliance rose to 93.4–96.3%. Restating one constraint in the first turn after the compaction cut violations from 30% to 13%. That result comes from one synthetic task with 100 continuations, not from coding. The authors test their own fix [S2].
- A method that prepares indexed summaries in the background and adds them to a stable prefix improved quality and cut cost by up to 25.4% on coding sessions. Microsoft tests its own method [S8].
- A trained working-state summary raised SWE-bench Verified from 30.4% to 39.6% for one model of 30B parameters. The authors test their own method [S10].
- **Against:** writing the context to a file that the agent may read, without putting it back, did not beat a plain summary [S1]. So a note on disk is not enough. The text must come back into the context.

### 3. A new context that reads files (moderate to strong)

- A handoff note with fixed fields cut prompt tokens by 42–63% against the same repository without a note. It raised the solved rate for only one of three models [S5].
- Carrying the conversation gave no gain over a new context on chains of dependent bug fixes, over seven models: 36.9% against 36.5% per bug. Runs that received correct earlier code scored 58.9% [S6].
- A stronger model did better with the history dropped, in both families of models. For one weaker model a summary was better than the raw history. For the other family the raw history was best: 79% against 72-75% with a summary [S7].

### 4. What vendors document (vendor claims)

- **Claude Code** loads again the instruction files, the rules without a path filter, auto memory and the paths of five recent files. It does not load again the first request [S12]. The details are in [compaction hooks](compaction-hooks.md).
- **GitHub Copilot** keeps a structured summary, "any original user instructions" and the state of plans and to-do lists [S17].
- **OpenAI** documents an opaque item that "carries forward key prior state and reasoning". **Google Gemini CLI** replaces the whole context with a summary [S18].

### 5. Open-source tools that do it (weak: readmes, and one script or hook file for three of them)

Six tools were found. Each one writes a note with a script and prints it after the compaction. Each one leaves the upkeep of the note to the agent, and none documents what happens when a subagent compacts. Three examples: [post_compact_reminder](https://github.com/Dicklesworthstone/post_compact_reminder) prints a fixed reminder [S20], [harness-anchor](https://github.com/Redtropig/harness-anchor) reads state files that skills must keep current [S21], and [hipocampo](https://github.com/JhouCode/hipocampo) prints a file of live state and "does not measure" whether the model used it [S22].

## What this means for the method

- The compaction stays a safety net. The best defence is still a state file that is updated after each unit.
- A mechanism that puts content back is worth its cost, if it does not depend on the agent. A note that the agent must maintain adds a second home for the state and does not remove the dependence.
- What is put back matters more than how much: rules, limits, open questions and the request come first.
- None of this repairs a tired context or unfinished reasoning in the middle of a unit. Only a planned end does.

## Disagreements and limits

- No study measures a script that reads the transcript and puts messages back word for word. The support comes from designs that are near: a registry of constraints, summaries on a stable prefix, a handoff note, a trained summary (inference).
- Most sources are preprints of 2026, and several authors test their own tool [S2][S3][S8][S10].
- The benchmarks build new programs or solve single issues. None runs a long, approved plan in a large existing code base.
- Three tools were read from their readme and from one script or hook file. The other three only from a readme. No tool was run.

## To test ourselves

1. Plant rules and decisions in a long session. Which ones survive a compaction with the mechanism, and which without it?
2. The same in a subagent, with a small compaction window.
3. Compact twice. Is the text put back both times, and only once?
4. Does the agent follow the text that was put back, or does it start the old request again?

## Sources

| ID | Source | Date or version | How it was read | Who wrote it, and what they own |
|---|---|---|---|---|
| S1 | [Benchmarks Are Surprisingly Compaction-Friendly](https://arxiv.org/abs/2610.31778) | v2, Nov 2026 | HTML, main body, read again as raw text by a second agent | Preprint, independent. Own benchmarks |
| S2 | [Lost in Context Compaction](https://arxiv.org/abs/2608.11242) | Jul 2026 | HTML, main body, read again as raw text by a second agent | Preprint, independent. Own fix |
| S3 | [CompAct-Bench](https://arxiv.org/abs/2611.25673) | Nov 2026 | HTML, main body, read again as raw text by a second agent | Preprint, independent. Own benchmark |
| S4 | [Wait... what was I doing?](https://arxiv.org/abs/2611.38421) | Nov 2026 | HTML, main body, read again as raw text by a second agent | Preprint, independent. Own tool |
| S5 | [Handoff Debt](https://arxiv.org/abs/2606.02875) | v2, Aug 2026 | HTML, main body, read again as raw text by a second agent | Preprint, independent. Own method |
| S6 | [ChainSWE](https://arxiv.org/abs/2607.02606) | Jul 2026 | HTML, main body, read again as raw text by a second agent | Preprint, independent. Own benchmark |
| S7 | [The Handoff Tax](https://arxiv.org/abs/2608.24358) | Aug 2026 | HTML, main body, read again as raw text by a second agent | Preprint, independent. Own benchmark |
| S8 | [CompactionBench and APEC](https://www.microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench/) | Nov 2026 | Abstract page only, by a research agent | Microsoft and UIUC. Sells Copilot. Own method |
| S10 | [AutoCompact](https://arxiv.org/abs/2610.02163) | Oct 2026 | Abstract and HTML, read again as raw text by a second agent | Preprint, independent. Own method |
| S12 | [Claude Code, context window](https://code.claude.com/docs/en/context-window) | Read on 2026-12-29 | Raw text. The table of what survives a compaction was read here | Anthropic. Sells Claude Code |
| S17 | [Copilot, managing context](https://docs.github.com/en/copilot/concepts/prompting-and-context/context-management) | Read on 2026-12-29 | Raw text, by a research agent | GitHub and Microsoft. Sells Copilot |
| S18 | [OpenAI, compaction](https://developers.openai.com/api/docs/guides/compaction) and [Gemini CLI commands](https://geminicli.com/docs/reference/commands) | Read on 2026-12-29 | Raw text, by a research agent | OpenAI and Google. Sell the products |
| S20 | [post_compact_reminder](https://github.com/Dicklesworthstone/post_compact_reminder) | Last push 2026-10-14 | Readme and one script or hook file, raw text, read again by a second agent | One person. Own tool |
| S21 | [harness-anchor](https://github.com/Redtropig/harness-anchor) | Last push 2026-12-24 | Readme and one script or hook file, raw text, read again by a second agent | One person. Own tool |
| S22 | [hipocampo](https://github.com/JhouCode/hipocampo) | Last push 2026-11-16 | Readme and one script or hook file, raw text, read again by a second agent | One person. Own tool |

## Not verified

- The baselines and the full results of CompactionBench: only the abstract page was read.
- The code of the six tools: hook reliability and what they do in a subagent.
- "We Are What We Repeatedly Do" (EACL 2026): OpenReview refused automated access, and the PDF did not convert to text. Title and place only.
- Whether Gemini CLI compresses by itself when the context is full. Only the manual command is documented.
- The older result on the position of an instruction in a long context: not read again.
