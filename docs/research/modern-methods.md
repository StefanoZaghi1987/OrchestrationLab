# Which modern methods exist for running long AI coding work, and how can they be combined?

Researched: 2026-12-22

## Short answer

The five named methods reduce to **three basic run shapes**: one continuous session, a chain of fresh sessions, and a coordinator with workers. Planner/worker systems are the third shape at a larger scale. Spec-driven kits are not a run shape: they prepare the written plan that any shape can execute. Parallel work and independent checking are options you add to a shape.

On recent models, a single agent is a strong default. Extra agents usually add cost, and add quality mainly on hard tasks. Confidence is **moderate** for the comparison of one agent with many, and **low** for the rest. Almost no controlled study covers long changes in an existing code base, and we found no controlled test of the Ralph loop itself.

## Findings

A *context* is the text a model can see while it works. A *fresh* context starts empty, so it knows only what it reads from files.

### 1. One continuous session: simple, and hard to beat on recent models

**How it works.** One agent keeps working. When the context fills, the tool summarises it. In Claude Code, `/goal` starts a new turn until a second, small model judges a stated condition to be met. That judge reads only the conversation. It runs no commands and reads no files [S1].

**Assumes.** The summary keeps what matters.

**Evidence (moderate).**
- One study optimised single-agent and multi-agent systems equally. On the two newest models tested, no multi-agent system beat the best single agent when compute was equal. Its coding test used short issue fixes, not long work [S2].
- An independent study of whole-program building found that subagents added about 1 to 5 points at 2.6 to 3.8 times the cost. At equal cost, the single agent matched or beat them [S3].

**Known failures.**
- Early stopping. With Claude Opus 5.5, one agent stopped at 81.7% on a hard task. It reached 91.1% when made to continue, and 91.5% when told to probe a reference program first (single runs) [S3].
- Stalling at one score for almost 5 of 8 hours [S3].

### 2. Chain of fresh sessions: a faster restart, not a proven better result

**How it works.** The original "Ralph" is a shell loop that gives the same prompt to a new agent each time. Each pass does one task. Plan and specs live in files [S4]. The Ralph Playbook adds a planning mode, tests as a gate, and one commit per task [S5].

**Assumes.** Good files, small tasks, and automatic checks that reject bad work. Permission prompts must be off, so a sandbox is the only security boundary [S5].

**Evidence (moderate for the restart effect, weak for the full loop).**
- The best test found took code from runs of 8 to 12 hours, then either resumed the session or cleared the context every 3 hours. The fresh chain led during the first hour in all six comparisons. Its *final* score was clearly higher in only one of six [S3]. This used Codex on three from-scratch programs, not Claude Code.
- Success stories for Ralph come from its author and users. Thoughtworks rated it "Assess" and noted "significant token cost" [S6].

**Known failures.**
- The author reports duplicate implementations, placeholder code and waking up to a broken code base [S4].
- He recommends it for new projects and writes (opinion) that there is "no way in heck" he would use it in an existing code base [S4].
- Fresh context does not stop design decay. In SlopCodeBench, 15 agents extended their own code over many steps, without the earlier conversation. Code structure got worse in 77% of runs. Better prompts did not stop the decline [S7]. A continuous session was not compared.

### 3. Coordinator with subagents: context isolation at a price

**How it works.** A main agent delegates pieces. Each worker has its own context and returns a summary [S8]. In a Claude Code *workflow*, a script holds the loop and the intermediate results instead of the main agent [S9].

**Assumes.** The work splits into parts with few links, and short reports carry enough information.

**Evidence (moderate, mixed).**
- *Against:* a benchmark company built 50 web apps with each setup. Teams cost 1.8 to 5.1 times as much. Only one of four score gains was statistically significant. Claude Opus 5.5 teams were *slower* than one agent. Each setup ran once [S10].
- *For:* CAID, a manager with workers in separate git worktrees, beat a single agent on building libraries. With Claude Sonnet 4.5 the gain was 6 points, but the run was slower and cost about four times as much. Own tool, old model [S11].
- *For, in very long runs:* with Opus 5.5, subagents ended higher on both tasks tested, at about twice the cost (single runs) [S3].
- *Depends on the task:* a study of 260 configurations found effects from +80.8% to −70.0%. The worst case was step-by-step planning. Each coding benchmark had only 20 tasks [S12].

**Known failures.** With eight workers, CAID gave several of them functions in the same file, which created integration risk [S11]. Anthropic's documentation says a subagent can be slower because it must gather context again. It also says a fresh reviewer helps, but delegation alone does not improve an answer [S13].

### 4. Planner/worker systems: possible at large scale, quality not measured

**How it works.** In Cursor's final design, planners write tasks and never code. They can start sub-planners. Workers use their own copy of the repository and send back one handoff report [S14].

**Assumes.** Very large scope, a big budget, and tolerance for errors.

**Evidence (vendor claim).** Cursor reports a browser of over one million lines in about a week, and a three-week migration in its own code base (+266K/−193K lines) that "still needs careful review" [S15]. No control group, no quality score.

**Known failures.**
- Equal agents sharing a lock file: 20 agents slowed to the output of two or three, and avoided hard tasks [S15].
- One agent with too many roles claimed completion too early, and a central integrator became a bottleneck [S14].
- Requiring every commit to be fully correct slowed everything. Cursor accepted a steady error rate, with a final clean-up pass [S14]. That does not fit a quality-first goal (inference).

### 5. Spec-driven kits: a way to prepare work, not to run it

**How they work.** Spec Kit, Kiro and OpenSpec all produce requirements, a design or plan, and a task list, and then implement it [S16][S17][S18]. Kiro can also run independent tasks in parallel waves [S17].

**Assumes.** Someone reviews the spec, and it stays in step with the code.

**Evidence (weak).**
- In five existing repositories, the full Spec Kit flow scored 3.51 out of 5, against 3.46 for direct implementation. The flows had different time limits (90 and 40 minutes), and the judge was a model. Checks against the real repository raised the full flow to 3.66, but in a small blind human test the version *without* those checks got more votes [S19].
- In interviews, users reported more reliable agents but higher planning and review costs. One team saw two to three times the tokens. They could not rule out better models as the cause [S20].
- A study of 88,052 pull requests found no link between spec artifacts and fewer defects [S21]. **It is often misread.** 97.5% of its "specs" were references to issues or tickets, and no repository committed output from a spec kit. The author says kit adoption remains untested.

**Known failures.** Agents drift from the spec, and specs go stale [S20]. In one audit of a gated workflow, the agent that judged its own checks was the weak point. It flagged undeclared changes in 11 of 247 checks and stopped in only four [S22]. There was no control group.

### 6. Same idea, different name

Inference from the descriptions above.

| Name | What it really is |
|---|---|
| Ralph loop | Chain of fresh sessions, started by a script |
| Claude Code `ralph-loop` plugin | One continuous session: a hook repeats the prompt "inside your current session" [S23] |
| `/goal` | One continuous session with a separate stop judge |
| Workflow script | Coordinator with workers, where the coordinator is code |
| Planner/worker system | Coordinator with workers, nested and parallel |
| 16 agents building a C compiler [S24] | Several chains of fresh sessions in parallel, with no coordinator |
| Spec kit | Preparation of the plan, plus gates |

Note the plugin: the same name covers opposite choices about context.

The real differences: when a context ends, who picks the next task, where progress is stored, and what runs at the same time.

## What this means for choosing a run shape

All points here are inference.

1. **Three shapes are enough**, if each has settings for parallelism, checking and human gates. Peer teams fit as parallel chains.
2. **An approved plan already gives the main benefit a spec kit offers.** Do not add a kit at execution. Do check the plan against the current code.
3. **Start by considering one session** with a clear end condition and real tests. Move to a chain when the plan is long or progress stalls. Move to a coordinator when parts are truly separate or the main context must stay clean.
4. **Useful combinations:**
   - Chain plus subagents for searching. Ralph already does this [S4].
   - Coordinator plus workers, one task at a time: clean context, no merge risk.
   - Any shape plus a fresh reviewer.
   - Chain of phases, with a small coordinator inside each phase.
5. **Bad combinations:** many writers on the same files; a loop without a reliable automatic check; a coordinator that also codes, reviews and judges the end.
6. **Recheck with each model generation.** Anthropic removed context resets, and later work sprints, from its own harness as models improved, but kept the planner and the evaluator [S25].

## Disagreements and limits

- **Does fresh context help?** [S2] finds no accuracy gain on the newest models. [S3] finds a faster restart in very long runs. Both can be true: the first tests mostly shorter tasks.
- **Can peers share a lock file?** Cursor says it failed with 20 agents [S15]. Anthropic's compiler project used lock files with 16, but reports that new work often broke existing features [S24].
- **Transfer is the largest gap.** The long studies build new programs. The studies on existing code use short tasks.
- Many results rest on one to three runs. In [S3], two runs of the same setup differed by about 7 points on average.

## To test ourselves

1. On one approved plan in an existing code base, does a chain of fresh sessions give fewer review findings than one continuous session, at similar cost?
2. Does a coordinator with *sequential* workers beat a plain chain, or only cost more?
3. How often does each shape stop before the plan is complete?

Run each at least three times.

## Sources

"Raw text" means the downloaded page was searched and the relevant parts read, not always every page in full.

| ID | Source and link | Date or version | How read | Type |
|---|---|---|---|---|
| S1 | [Claude Code docs: goal](https://code.claude.com/docs/en/goal.md) | read 2026-12-22 | Raw text | Official documentation |
| S2 | [What Do Additional Agents Buy?](https://arxiv.org/abs/2612.28759) | 2026-12-17 | Raw text | Preprint; Sonnet 4.6 and 5, Gemini 3.8 Flash, Qwen3-235B |
| S3 | [When Are Parallel Subagents Effective for Coding?](https://arxiv.org/abs/2611.33893) | 2026-11-25 | Raw text | Preprint, university; GPT-5.6 to 6.1 Sol, smaller repeat with Opus 5.5 |
| S4 | [Ralph Wiggum as a "software engineer"](https://ghuntley.com/ralph/) | 2025-07-14, updated 2026-02-19 | Raw text | Method author, opinion |
| S5 | [The Ralph Playbook](https://claytonfarr.github.io/ralph-playbook/) | read 2026-12-22 | Raw text | Practitioner guide, opinion |
| S6 | [Technology Radar: Ralph loop](https://www.thoughtworks.com/radar/techniques/ralph-loop) | 2026-04-15, not in current edition | Raw text | Expert opinion |
| S7 | [SlopCodeBench](https://arxiv.org/abs/2603.24755) | v2, 2026-05-07 | Raw text | Paper; 15 agents, 36 problems, 196 steps |
| S8 | [Claude Code docs: subagents](https://code.claude.com/docs/en/sub-agents.md) | read 2026-12-22 | Raw text | Official documentation |
| S9 | [Claude Code docs: workflows](https://code.claude.com/docs/en/workflows.md) | read 2026-12-22 | Raw text | Official documentation |
| S10 | [Do Agent Teams Pay Off?](https://www.vals.ai/research/multi-agent-vibe-code-bench) | 2026-10-09 | Raw text | Benchmark company, own benchmark; GPT 6 Sol, Opus 5.5 |
| S11 | [Effective Strategies for Asynchronous Software Engineering Agents (CAID)](https://arxiv.org/abs/2603.21489) | 2026-03 | Raw text | Preprint, authors' own tool; Sonnet 4.5, GLM 4.7, MiniMax 2.5 |
| S12 | [Towards a Science of Scaling Agent Systems](https://arxiv.org/abs/2512.08296) | 2025-12-09, updated 2026-04-08 | Raw text | Preprint; three model families, now mostly old |
| S13 | [Claude Code docs: best practices](https://code.claude.com/docs/en/best-practices.md) | read 2026-12-22 | Raw text | Official documentation |
| S14 | [Cursor: self-driving codebases](https://cursor.com/blog/self-driving-codebases) | 2026-02-05 | Raw text | Vendor engineering post |
| S15 | [Cursor: scaling agents](https://cursor.com/blog/scaling-agents) | 2026-01-14 | Raw text | Vendor engineering post; GPT-5.2, Opus 4.5 |
| S16 | [GitHub Spec Kit README](https://github.com/github/spec-kit) | main branch, 2026-12-22 | Raw text | Tool repository |
| S17 | [Kiro docs: specs](https://kiro.dev/docs/specs/) | 2026-12-15 | Raw text | Official documentation |
| S18 | [OpenSpec README](https://github.com/Fission-AI/OpenSpec) | main branch, 2026-12-22 | Raw text | Tool repository |
| S19 | [Spec Kit Agents](https://arxiv.org/abs/2604.05278) | 2026-04-07 | Raw text | Preprint, authors' own tool; MiniMax-M2.5, 32 features |
| S20 | [Spec-Driven Development as Prescribed and as Practiced](https://arxiv.org/abs/2608.25202) | 2026-08-25, updated 2026-11-16 | Raw text | Preprint; 21 interviews, Reddit, 266 repositories |
| S21 | [Specification Artifacts Do Not Reduce Defects](https://drops.dagstuhl.de/storage/00lipics/lipics-vol394-esem2026/LIPIcs.ESEM.2026.84/LIPIcs.ESEM.2026.84.pdf) | ESEM 2026 | Raw text | Conference paper, observational |
| S22 | [A Gated Spec-Driven Workflow](https://arxiv.org/abs/2611.05094) | 2026-11-03 | Raw text | Preprint, authors' own workflow |
| S23 | [ralph-loop plugin README](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/ralph-loop/README.md) | main branch, 2026-12-22 | Raw text | Tool repository |
| S24 | [Building a C compiler with parallel Claudes](https://www.anthropic.com/engineering/building-c-compiler) | 2026 | Model-made summary with quotes | Vendor engineering post |
| S25 | [Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps) | 2026 | Model-made summary with quotes | Vendor engineering post; Opus 4.5 and 4.6 |

## Not verified

- *Effective harnesses for long-running agents* and two Claude articles on multi-agent systems and coordination patterns: known to be unreadable, not retried.
- [When to Use Subagents](https://arxiv.org/abs/2609.19759): only the abstract and introduction were read. It says subagents help when parts have few links. Not used as evidence.
- [StaminaBench](https://arxiv.org/abs/2606.19613): only parts were read. It reports that test feedback with retries helps greatly. Not used as evidence.
- [SWE-Marathon](https://arxiv.org/abs/2606.07682), [CompactionBench](https://microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench) and [single versus multi-agent at equal thinking budget](https://arxiv.org/abs/2604.02460): found in search, not opened.
