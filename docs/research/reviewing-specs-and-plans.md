# How much review do a specification and a plan need before AI agents implement them, and how can that review cost less?

Researched: 2026-12-22

## Short answer

Missing or contradictory requirements clearly harm coding agents, so some review pays back. The best-supported actions are cheap: answer open questions before coding, and make behaviour, interfaces and acceptance checks explicit. After that, one review with fresh context is a sensible default; later rounds find some real problems but mostly noise. Scripts should check what needs no judgement, and a person should read the decisions and acceptance criteria. Confidence is **moderate** on the harm and on clarifying early, and **low** on the ideal amount of review: I found no controlled study of reviewing a full plan for long work in an existing code base.

## Findings

"Points" are percentage points. *Precision* is the share of findings that are real.

### 1. Missing information costs a lot (strong for large gaps, weak for wording flaws)

| Study | Full information | Information removed |
| :- | :- | :- |
| 500 repository issues, Claude Sonnet 4.5 [S1] | 70.8% solved | 54.8% |
| 100 new-software tasks, GPT-5.6 Luna [S2] | 75% | 6% |
| 51 single-class tasks, one agent, Claude Sonnet [S3] | 89% of tests passed | 56% |

Information was removed on purpose, so a normal imperfect spec should do less harm (inference).

On 163 real tasks, a model judge blamed missed requirements for 24.5–46.0% of runs, and planning for 5.5–17.8% [S4]. On small puzzles, contradictions were the worst defect: GPT-4 (old) fell from 73.8% to 6.7% [S5]. In a small study of vague wording, scores usually fell, but no correlation stayed significant after correction [S6].

### 2. Asking before coding helps; asking during coding may not (moderate)

- Sonnet 4.5 told to ask reached 70.4%, against 54.8% without questions, and cost less: $1.40 against $1.80 per task. A separate agent that decided when to ask scored about the same, at $3.50. The simple prompt failed with Kimi K2.6 (47.2%) [S1].
- On new software, two models scored 49% and 39% with questions before coding, but 26% and 13% when questions and coding were mixed. Both stayed 26–32 points below complete requirements [S2].
- Better agents explored the code first, then asked only what it could not tell them: about four questions per task [S7].

Limit: a model with the answers played the user. A real person's time is not counted.

### 3. Reviewing a plan before coding: promising, thinly tested (weak)

- **For:** one tool turns the plan into a structured design, then checks and repairs it. Without checks and repair, results fell by over 10 points on five benchmarks. Without only the scripted check, they fell by about 2 to 12 [S8]. These are small programming problems.
- **For, with a warning:** a plugin that makes Claude criticise its own plan reports 74.8% against 60.0%. Most of that gap comes from 78 tasks where the baseline produced no patch. On the other 422 the gain is 3.3 points (interval −0.2 to +6.4), at twice the cost [S9].
- **Neutral:** 16 developers reviewed plans in a structured view and in normal plan mode. All 32 results, and 16 made without a plan, passed the ticket tests. The structured view took 18 minutes instead of 8, but led to more added tests and fewer forgotten commitments [S10].
- **A correct plan is valuable:** on 20 long command-line tasks, injecting a key plan without code raised Claude Opus 4.6 from 16.7% to 58.3% [S11]. This does not test review.

### 4. The "100 times more expensive later" rule is not reliable (strong)

A well-known list says fixing a problem after delivery is "often 100 times" more expensive, but about 5:1 for small, non-critical systems [S12]. A study of 171 projects found no consistent or large rise in repair time. Of nine sources behind one popular cost table, only one rested on real project data [S13]. Limits: mostly small projects, one disciplined process, and repair time only, not business damage.

A better reason for review is that agents build on earlier mistakes; see [verification](verification.md), finding 1.

### 5. Who finds what (moderate for people, weak for models on specs)

- **Number of people.** In 88 industrial *code* inspections, two reviewers beat one, and four did no better than two. Only 13% of issues noted in preparation were true defects [S14].
- **Viewpoints.** Reviews from set perspectives are reported to catch 35% more defects than undirected ones [S12]. Replications seem to disagree (see "Not verified").
- **A person with a chatbot.** For 34 students, ChatGPT support lowered detection of wording problems by about 8% and saved no time [S15].
- **An old model alone.** GPT-4-Turbo reported few problems in requirements documents, and they rarely matched the reference list [S16].
- **Several agents.** Keeping findings shared by two of three independent reviews gave a combined score (F1) of 0.393, against 0.376 for one review: little gain for three times the reviews [S17].
- **Fresh context, another model.** See [verification](verification.md), findings 5 and 6.

I found no study comparing these options on the same implementation plan.

### 6. Later rounds: real finds, high noise, risk of damage (moderate)

- With planted errors in 30 artifacts, a second round found slightly more errors but 62% more false ones. Precision fell from 0.30 to 0.20 [S17].
- In an audit of one spec-driven workflow, the first review reported a blocking problem in 15 of 20 artifacts. Unrequested re-reviews used 75.3% of reviewer tokens in three projects [S18].
- **Against a strict one-round limit:** 6 of 30 re-reviews that followed a report *without* blocking findings did report one in the changed document. Nobody checked whether these were real [S18].
- Over 20 large delegated edits, strong 2026 models damaged 25% of document content on average. Damage grew with length and number of edits [S19].

I found no direct test of reviewing only the changed parts. It should save tokens but can miss conflicts with unchanged text (inference).

### 7. Scripts can take over part of the work (moderate for wording, inference for structure)

An automatic check for vague wording reached 59% precision and found 82% of the real problems, with high variation [S20]. That suits hints, not a gate. GitHub Spec Kit's read-only `analyze` command looks for duplicates, contradictions and requirements without tasks, with at most 50 findings [S21]. A model runs it, but its coverage check could be a script if every item has an ID.

### 8. Detail interfaces and checks, not code (weak to moderate)

- **For detail:** when two agents each wrote half a class, passing tests fell from 58% with full descriptions to 25% with bare signatures. The agents were deliberately given different habits [S3].
- **For exact interfaces:** in one contract-change scenario, a vague warning gave 0 of 15 clean merges. Naming scope, contract and merge order gave 15 of 15 [S22].
- **Against more steps:** in 16,991 runs with older or small models, a standard workflow plan helped, but a poor one hurt more than none. Extra early phases could lower results [S23].
- **On splitting:** giving one task in several steps about doubled cost, with no stable change in success [S24].

I found no direct comparison of a very detailed feature plan with a medium one. For unit size and file overlap, see [parallel work](parallel-work.md).

### 9. People often skim (moderate)

In interviews with 21 practitioners, most tool users read specs only partly or gave the review to agents. The authors warn that full delegation removes the point where a person decides what the system should do, and suggest focusing human effort on acceptance criteria [S25].

## What this means for choosing a run shape

All points here are inference. A light process for one developer:

1. **Clarify.** The agent reads the code, then asks only what the code cannot answer. Answers go into the spec.
2. **Run a script.** Check links, file paths (exists, or marked "new"), unique IDs, undefined terms, circular dependencies, requirement → unit → check, and files shared by parallel units.
3. **One fresh review** of the documents against the code. Ask only for problems that cause wrong behaviour, a blocked unit or an impossible check. Require a location and a consequence. Allow "no problems found".
4. **The person reads** goal, limits, decisions, interfaces and acceptance criteria, and judges the findings.
5. **Fix with small edits,** read the diff, rerun the script.
6. **Stop,** unless a fix changed a decision, interface or dependency. Then review that change and everything that refers to it, once.

| Risk | Review |
| :- | :- |
| Small, clear, easy to undo | Script and a quick read |
| Normal multi-unit change | The process above |
| Security, data migration, public interface, many parallel units | Add a second reviewer with a different focus, in parallel |

The more parallel the run, the more its interfaces deserve review.

## Disagreements and limits

- **Does planning itself help?** [S11] and [S23] say yes; [S9] and [S10] saw no gain in tests passed. Task difficulty may explain this.
- **Transfer:** most studies use single issues, puzzles or new programs. Inspection studies concern human authors.
- **Independence:** [S8], [S9], [S10], [S18] and [S22] evaluate the authors' own tool or workflow.

## To test ourselves

1. On three real plans, how many findings of the first and second review lead to an accepted change?
2. Which implementation problems could the script, the reviewer or the person have caught in the plan?
3. Does reviewing the diff plus its references miss problems that a full second review finds?

## Sources

| ID | Source and link | Date or version | How read (raw text / summary) | Type |
| :- | :- | :- | :- | :- |
| S1 | [Ask or Assume?](https://arxiv.org/abs/2603.26233) | Mar 2026 | Raw text, results and cost appendix | Preprint; authors' own scaffold |
| S2 | [SWE-Clar](https://arxiv.org/abs/2610.31854) | Oct 2026 | Raw text, results and appendices C–D | Preprint; Upwork and universities |
| S3 | [The Specification Gap](https://arxiv.org/abs/2603.24284) | 25 Mar 2026 | Raw text, main results | Preprint; single author |
| S4 | [SWE-RPG](https://arxiv.org/abs/2608.09072) | Aug 2026 | Raw text, method and results | Preprint; 18 agent–model pairs, 2 runs each |
| S5 | [When Prompts Go Wrong](https://arxiv.org/abs/2507.20439) | Jul 2025 | Raw text, key sections | Preprint; old models |
| S6 | [Requirement Smells in LLM-Based Code Generation](https://arxiv.org/abs/2609.29208) | Sep 2026 | Raw text, key sections | Preprint; GPT-4o and DeepSeek-V3, 4 small games |
| S7 | [Ambig-SWE](https://arxiv.org/abs/2502.13069) | v3, ICLR 2026 | Raw text, key sections | Paper; models up to Claude Sonnet 4 |
| S8 | [PaveDSL](https://aclanthology.org/2026.findings-emnlp.1950.pdf) | EMNLP Findings 2026 | Raw text, main results and ablation | Paper; authors' own tool |
| S9 | [Planman](https://rusdyn.github.io/planman) | Read 2026-12-22 | Raw text | Tool author's page; Claude Opus 4.6 |
| S10 | [Waypoint](https://arxiv.org/abs/2611.36197) | Nov 2026 | Raw text, study sections | Preprint; authors' own tool; Sonnet 5 and GPT-5.6 Sol |
| S11 | [LongCLI-Bench](https://arxiv.org/abs/2602.14337) | Feb 2026 | Raw text, collaboration section | Preprint; 20 tasks |
| S12 | [Software Defect Reduction Top 10 List](https://www.cs.umd.edu/projects/SoftEng/ESEG/papers/82.78.pdf) | Jan 2001 | Raw text | Expert summary of older studies |
| S13 | [Are Delayed Issues Harder to Resolve?](https://arxiv.org/abs/1609.04886) | 2016 | Raw text, key sections | Paper, observational |
| S14 | [Experiment on code inspections in large-scale development](https://userweb.cs.txstate.edu/~rp31/papersSQ/PorterEtAl_TSE.pdf), with [author's summary](https://www.cs.umd.edu/~aporter/html/structure.html) | IEEE TSE, Jun 1997 | Raw text, key sections | Peer-reviewed field experiment |
| S15 | [Negative Effect of LLMs on Requirements Inspection](https://arxiv.org/abs/2608.21298) | Aug 2026 | Raw text, key sections | Preprint; controlled experiment |
| S16 | [Can LLMs Compete with Human Requirements Reviewers?](https://publica.fraunhofer.de/entities/publication/4623b22a-2024-4e16-b4ba-3ecef1a1ca20) | PROFES 2024 | Raw text, abstract only | Conference paper; old models |
| S17 | [More Rounds, More Noise](https://arxiv.org/abs/2603.16244) | 17 Mar 2026 | Raw text, main results | Preprint; Claude Opus 4.6, single author |
| S18 | [A Gated Spec-Driven Workflow](https://arxiv.org/abs/2611.05094) | 3 Nov 2026 | Raw text, results | Preprint; authors' own workflow, no control group |
| S19 | [LLMs Corrupt Your Documents When You Delegate](https://arxiv.org/abs/2604.15597) | Apr 2026 | Raw text, key sections | Preprint; Microsoft Research |
| S20 | [Rapid Quality Assurance with Requirements Smells](https://arxiv.org/abs/1611.08847) | 2016 | Raw text, abstract and parts | Paper; authors' own tool, industrial cases |
| S21 | [Spec Kit `analyze` command](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md) | main branch, 2026-12-22 | Raw text, searched | Tool repository |
| S22 | [NP-Bench](https://arxiv.org/abs/2610.07261) | 5 Oct 2026 | Raw text, live results | Preprint; author's own tool |
| S23 | [From Plan to Action](https://arxiv.org/abs/2604.12147) | 13 Apr 2026 | Raw text, key sections | Preprint; GPT-5 mini, DeepSeek, Devstral-small |
| S24 | [SWE-TaskFlow](https://arxiv.org/abs/2610.09633) | v2, 11 Oct 2026 | Raw text, key sections | Opinion paper with pilot; 700 tasks, no significance test |
| S25 | [Spec-Driven Development as Prescribed and as Practiced](https://arxiv.org/abs/2608.25202) | Aug 2026 | Raw text, review sections | Preprint; interviews and repositories |

## Not verified

- A study with 30 students questioning whether several perspectives find more than one (Regnell and others): the download was refused (HTTP 403). The replications of perspective-based reading were seen only in search results.
- A study of models judging architecture documents (arXiv 2601.19693): no HTML version; not read.
- Found in search, not opened: Contract-Coding (2604.13100), STORM (2605.20563), and a critic-model study (2606.21811).
- Opened only in part and not used: CLARITI (2604.14624), SLUMP (2603.17104), design-document review (2509.09975), plan-then-code on puzzles (2603.03406). Downloaded, not read: Co-coder (2606.00953), self-critique of plans (2310.08118).
