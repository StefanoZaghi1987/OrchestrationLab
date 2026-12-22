# Which parts of an orchestration method are portable across coding-agent harnesses, and which need an adapter?

Researched: 2026-12-22

A **harness** is the program that runs the model, its tools and its permissions (Claude Code, Codex CLI and so on). An **adapter** is a short page that maps neutral steps to one harness's commands.

## Short answer

The **method** is portable: decisions, file formats, stop rules, handoff content, review criteria. The **mechanics** are not: how to start a subagent, block an action, resume, isolate or loop. The file format `SKILL.md` is shared by all six products checked, but only `name`, `description` and the Markdown body can be relied on, and even `description` is no longer shown to the model by default in Codex CLI. No single project folder is documented for both Claude Code and Codex.
Confidence is high for documented features (official documentation, read as raw text) and low for equal *behaviour*: we ran nothing, and one benchmark shows that the harness changes how much the same skills help.

## Findings

### 1. The Agent Skills standard is small (strong, documented)

| Field | Status in the standard [S1] |
| --- | --- |
| `name` | Required. 1-64 characters, lowercase letters, digits, hyphens; must match the folder name |
| `description` | Required. 1-1024 characters: what it does and when to use it |
| `license`, `compatibility`, `metadata` | Optional |
| `allowed-tools` | Optional and experimental; support "may vary" |

The standard recommends a body under 500 lines and 5,000 tokens, relative paths, and references one level deep [S1]. It does not say where skills live. Its guide for client authors calls `.agents/skills/` a "widely-adopted convention" and advises loading skills even when the name breaks the rules [S2].

### 2. The same file is read differently (strong, documented)

- **Folder.** Claude Code documents `.claude/skills/` [S3]. Codex documents `.agents/skills/` [S4]. We found neither path in the other product's skills page. Copilot CLI and OpenCode read both [S5][S6].
- **Selection.** Since version 0.176.0, Codex CLI gives the model only skill names and locations by default, not descriptions. OpenAI advises a name that describes the task, or an explicit mention [S4]. Claude Code uses `description` to decide [S3].
- **Name.** OpenCode takes the skill ID from the path and treats `name` as a label [S6].
- **`allowed-tools`.** In Claude Code and Copilot CLI it approves tools in advance [S3][S5]. In the Grok Build terminal it "does not grant or restrict tools" [S7]. It must never be the safety control (inference).
- **Consent.** Gemini CLI asks the user before it activates a skill [S8].

Fields outside the standard include `context`, `agent`, `model`, `hooks`, `paths` and `disable-model-invocation`. The last one also works in Copilot CLI, OpenCode and Grok Build [S5][S6][S7]. Codex puts the same choice in a separate file, `agents/openai.yaml` [S4]. Uploads to claude.ai or the Skills API **fail** on any field outside the six [S3].

### 3. AGENTS.md is widely read, with different rules (strong, documented)

AGENTS.md is plain Markdown with no required fields [S9]. It has belonged to the Agentic AI Foundation, under the Linux Foundation, since December 2025 [S10].

- **Claude Code** reads it directly from version 2.1.277, but by default only if there is no `CLAUDE.md` or `CLAUDE.local.md` in the working directory or above. A `CLAUDE.md` with the line `@AGENTS.md` covers the other cases. On Windows the documentation advises this import rather than a symbolic link [S11].
- **Codex** joins files from the root down to the working directory. `AGENTS.override.md` wins in its folder, and the total stops at 32 KiB by default [S12].
- **Gemini CLI** reads `GEMINI.md` unless `context.fileName` is changed [S13].
- **Copilot CLI** merges `AGENTS.md`, `CLAUDE.md` and `GEMINI.md`, but a custom agent run as a subagent does not get them by default [S5].
- **OpenCode** prefers `AGENTS.md` and falls back to `CLAUDE.md` per folder [S14].

Consequence (inference): a worker's brief should contain the rules it needs, not assume it inherits them.

### 4. Capabilities: Claude Code and Codex CLI (strong, documented)

| Capability | Claude Code | Codex CLI |
| --- | --- | --- |
| Skills | Yes, `.claude/skills/` [S3] | Yes, `.agents/skills/` [S4] |
| Instruction file | `CLAUDE.md`, or `AGENTS.md` (finding 3) [S11] | `AGENTS.md` [S12] |
| Subagents | Yes; Markdown files in `.claude/agents/` [S15] | Yes; TOML files in `.codex/agents/` [S16] |
| Nested subagents | Yes, three layers by default [S15] | Limit not verified. The setting `max_depth` is ignored by the newer agent system [S17] |
| Hooks | Yes, settings files [S18] | Yes, `hooks.json` or `config.toml`; each must be trusted first [S19] |
| Headless mode (no user interface) | `claude -p` [S20] | `codex exec`, read-only by default [S21] |
| Resume | `--resume`, `--continue` [S22] | `codex resume`, `codex exec resume` [S21][S23] |
| Worktrees (separate Git checkouts) | `--worktree`; also per subagent [S22][S24] | `--worktree` on `exec` and `fork`, but not on `resume` [S23] |
| Permission modes | `default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions` [S25] | Sandbox level plus approval policy, or automatic review [S26] |
| Sandbox | Shell commands only, off by default, **not on native Windows** [S27] | On by default, **includes native Windows** [S28] |
| Goal or loop | `/goal`, `/loop` [S29] | `/goal` [S23]; a loop command: not verified |

Three differences affect orchestration directly:

1. **Permission to delegate.** Codex's subagent tool tells the model not to start subagents unless the user, AGENTS.md or a skill asks for it; asking for "depth" or "research" does not count [S17]. The skill must therefore request delegation in plain words.
2. **Read-only reviewers.** In Codex a custom agent cannot have its own sandbox: it inherits the parent's [S16]. In Claude Code the agent's tool list can be restricted [S15].
3. **"Goal" is not one feature.** In Claude Code a separate model checks the condition after each turn [S29]. The Codex page describes a persistent target and names no separate checker [S23].

### 5. Capabilities: the other four (documented)

Two products have changed. **Cursor is now Grok Build** [S30]: its documentation addresses redirect to Grok pages, and the older `cursor-agent` command is called legacy [S7][S31]. **Gemini CLI** is now aimed at enterprise licences; individual plans moved to Antigravity CLI in June 2026 [S32].

| Capability | Gemini CLI | Grok Build terminal (formerly Cursor) | Copilot CLI | OpenCode |
| --- | --- | --- | --- | --- |
| Skills | `.gemini/` or `.agents/skills/` [S8] | `.grok/skills/`; also reads Claude Code skills [S7] | `.github/`, `.agents/`, `.claude/skills/` [S5] | `.opencode/`, `.agents/`, `.claude/skills/` [S6] |
| Instruction file | `GEMINI.md`, configurable [S13] | `AGENTS.md`, `CLAUDE.md` [S33] | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` [S5] | `AGENTS.md`, then `CLAUDE.md` [S14] |
| Subagents | Yes [S34] | Yes [S35] | Yes [S5] | Yes, always in the background [S36] |
| Nested subagents | **No** [S34] | Not verified for the terminal | Yes; default 4 or 6, the page disagrees with itself [S5] | Yes; default 1 or 2, two pages disagree [S36][S37] |
| Hooks | Yes, own event names such as `BeforeTool` [S38] | Yes; also reads `.claude/settings.json` [S39] | Yes; also reads `.claude/settings.json` [S40] | Through JavaScript or TypeScript plugins [S41] |
| Headless mode | `gemini -p` [S42] | `grok -p` [S43] | `copilot -p` [S5] | `opencode run` [S44] |

Resume, worktrees, permission modes, sandbox and goals were not compared for these four; this does not mean they are absent.

### 6. A portable file does not give portable results (moderate)

SkillsBench ran 87 tasks in 18 model and harness combinations. Curated skills raised the average pass rate from 33.9% to 50.5%. The same model with the same skills scored differently by harness: Claude Opus 4.7 reached 61.2% in Claude Code and 53.1% in OpenHands; Gemini 3.1 Pro 60.8% in Gemini CLI and 52.8% in OpenHands; GPT-5.5 was nearly equal (66.5% in Codex, 67.3% in OpenHands) [S45].
Limits: the authors built the benchmark, newer models exist now, and it does not measure orchestration skills or long changes to an existing code base.

SkillBuffBench tried one task family in Codex and in Claude Code. Score differences did not repeat; time savings did. Harness, model and operator changed together, so the authors assign no cause [S46] (weak).

## What this means for choosing a run shape

All of this section is inference from the findings.

**Neutral core (`SKILL.md` and references):**
- the four choices, their criteria, and the alternatives with time, cost and risk;
- what a brief, a handoff file and a review report must contain;
- acceptance checks as ordinary project commands, and state kept in files and Git;
- roles by function ("a reviewer with fresh context that cannot edit"), not by product name;
- a fallback for each capability: no nesting means the main session starts all workers; no subagents means a new session with a handoff file.

**One adapter page per harness:**
- install folder and explicit call; instruction file rules;
- exact commands for delegate, resume, headless, worktree and goal;
- nesting limit, and what a subagent inherits;
- how "read-only" is enforced, and the sandbox state on Windows;
- hook file, event names and trust step;
- model and effort names; version and date checked.

A run shape that needs nested workers or a hard read-only reviewer is not neutral. The skill should check the capability before it offers that shape.

For distribution, keep one source and copy it to `.claude/skills/` and `.agents/skills/`. Avoid links: Git on Windows may check out a symbolic link as a text file [S11]. Some harnesses will find both copies, so keep them identical.

**Common mistakes in "portable" skills:**
1. Calling a skill portable because it loads.
2. Putting the trigger only in `description`; use a name that states the task.
3. Writing tool names, `$ARGUMENTS`, `${CLAUDE_SKILL_DIR}` or injected shell commands in the core. These belong to Claude Code [S3].
4. Using `allowed-tools`, or the sentence "do not edit", as a safety barrier.
5. Assuming subagents start by themselves, nest, or see the project rules.
6. Reusing hooks without testing event names, trust and failure behaviour.
7. Shipping only Bash scripts for Windows users. [Windows and WSL](windows-and-wsl.md) shows what else breaks between the two.

**MCP** (Model Context Protocol, a standard way to connect tools) does not solve this: it carries tools, not permissions or delegation. The core should not require an MCP server.

## Disagreements and limits

- Vendor pages contradict themselves on nesting depth (Copilot CLI, OpenCode). Test before relying on a number.
- Grok's claim of being "fully compatible with Claude Code" [S7] is a vendor claim. The same page gives `allowed-tools` a different meaning.
- Grok Build has two surfaces, desktop and terminal, with different folders and hooks [S31].
- These products change often, so every adapter needs a "last checked" date.
- We found no study of an *orchestration* skill moved between harnesses.

## To test ourselves

1. Does the skill start from a natural request in Claude Code and in Codex, with its final name and default settings?
2. Does Codex delegate when the skill asks, and can its subagents start others?
3. Does a "read-only" reviewer really fail to write in each harness on native Windows?
4. With both skill folders present, does any harness list the skill twice?
5. Can a session in one harness continue from a handoff file written by another?

## Sources

All pages were read on 2026-12-22. "Raw text" means a downloaded file, searched and read in the relevant parts, not a model summary.

| ID | Source and link | Date or version | How read | Type |
| --- | --- | --- | --- | --- |
| S1 | [Agent Skills specification](https://agentskills.io/specification) | Undated | Raw text | Standard |
| S2 | [Adding skills support](https://agentskills.io/client-implementation/adding-skills-support) | Undated | Raw text | Standard's guide |
| S3 | [Claude Code: skills](https://code.claude.com/docs/en/skills) | Undated | Raw text | Official docs |
| S4 | [Codex: build skills](https://learn.chatgpt.com/docs/build-skills) | Mentions 0.176.0 | Raw text | Official docs |
| S5 | [Copilot CLI command reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference) | Undated; latest release 1.0.129 | Raw text | Official docs |
| S6 | [OpenCode: skills](https://opencode.ai/docs/skills/) | V2; latest release 2.6.7 | Raw text | Official docs |
| S7 | [Grok Build: skills, plugins](https://docs.grok.com/build/features/skills-plugins-marketplaces) | Undated | Raw text | Official docs |
| S8 | [Gemini CLI: skills](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md) | Main branch; latest release 0.74.1 | Raw text | Official docs |
| S9 | [AGENTS.md](https://agents.md/) | Undated | Raw text | Format's site |
| S10 | [Linux Foundation announcement](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation) | 2025-12-09 | Raw text | Press release |
| S11 | [Claude Code: memory](https://code.claude.com/docs/en/memory) | Mentions 2.1.285 | Raw text | Official docs |
| S12 | [Codex: AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | Undated | Raw text | Official docs |
| S13 | [Gemini CLI: GEMINI.md](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-md.md) | Main branch | Raw text | Official docs |
| S14 | [OpenCode: instructions](https://opencode.ai/docs/instructions/) | V2 | Raw text | Official docs |
| S15 | [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents) | Undated | Raw text | Official docs |
| S16 | [Codex: subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) | Undated | Raw text | Official docs |
| S17 | Codex source: [multi_agents_spec.rs](https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/handlers/multi_agents_spec.rs), [config.schema.json](https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json) | Main branch; latest release 0.179.0 | Raw text | Source code |
| S18 | [Claude Code: hooks](https://code.claude.com/docs/en/hooks) | Undated | Raw text | Official docs |
| S19 | [Codex: hooks](https://learn.chatgpt.com/docs/hooks) | Undated | Raw text | Official docs |
| S20 | [Claude Code: headless](https://code.claude.com/docs/en/headless) | Undated | Raw text | Official docs |
| S21 | [Codex: non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode) | Undated | Raw text | Official docs |
| S22 | [Claude Code: CLI reference](https://code.claude.com/docs/en/cli-reference) | Undated | Raw text | Official docs |
| S23 | [Codex: developer commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli) | Undated | Raw text | Official docs |
| S24 | [Claude Code: worktrees](https://code.claude.com/docs/en/worktrees) | Undated | Raw text | Official docs |
| S25 | [Claude Code: permission modes](https://code.claude.com/docs/en/permission-modes) | Undated | Raw text | Official docs |
| S26 | Codex: [approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security), [permission modes](https://learn.chatgpt.com/docs/permission-modes) | Undated | Raw text | Official docs |
| S27 | [Claude Code: sandboxing](https://code.claude.com/docs/en/sandboxing) | Undated | Raw text | Official docs |
| S28 | Codex: [sandbox](https://learn.chatgpt.com/docs/sandboxing), [Windows sandbox](https://learn.chatgpt.com/docs/windows/windows-sandbox) | Undated | Raw text | Official docs |
| S29 | [Claude Code: goal](https://code.claude.com/docs/en/goal) | Undated | Raw text | Official docs |
| S30 | [Cursor changelog, site banner](https://cursor.com/changelog) | Entry of 2026-12-07 | Raw text | Vendor site |
| S31 | Grok Build desktop: [subagents](https://docs.grok.com/build/agents-window/subagents), [hooks](https://docs.grok.com/build/agents-window/hooks) | Undated | Raw text | Official docs |
| S32 | [Gemini CLI README](https://github.com/google-gemini/gemini-cli/blob/main/README.md) | Main branch | Raw text | Repository |
| S33 | [Grok Build: project rules](https://docs.grok.com/build/features/project-rules) | Undated | Raw text | Official docs |
| S34 | [Gemini CLI: subagents](https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md) | Main branch | Raw text | Official docs |
| S35 | [Grok Build: terminal subagents](https://docs.grok.com/build/features/subagents) | Undated | Raw text | Official docs |
| S36 | OpenCode: [agents](https://opencode.ai/docs/agents/), [tools](https://opencode.ai/docs/tools/) | V2 | Raw text | Official docs |
| S37 | [OpenCode: config](https://opencode.ai/docs/config/) | V2 | Raw text | Official docs |
| S38 | [Gemini CLI: hooks](https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/index.md) | Main branch | Raw text | Official docs |
| S39 | [Grok Build: terminal hooks](https://docs.grok.com/build/features/hooks) | Undated | Raw text | Official docs |
| S40 | [Copilot hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference) | Undated | Raw text | Official docs |
| S41 | OpenCode: [plugins](https://opencode.ai/docs/plugins/), [server plugins](https://opencode.ai/docs/build/plugins/server/) | V2 | Raw text | Official docs |
| S42 | [Gemini CLI: headless](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/headless.md) | Main branch | Raw text | Official docs |
| S43 | [Grok Build: headless](https://docs.grok.com/build/cli/headless-scripting) | Undated | Raw text | Official docs |
| S44 | [OpenCode: CLI](https://opencode.ai/docs/cli/) | V2 | Raw text | Official docs |
| S45 | [SkillsBench](https://arxiv.org/abs/2602.12670) | v4, 2026-06-14 | Raw text, main results | Paper by the benchmark's authors |
| S46 | [SkillBuffBench](https://arxiv.org/abs/2611.22017) | v3, 2026-12-20 | Raw text, abstract and harness comparison | Paper by the benchmark's authors |

## Not verified

- [Antigravity CLI migration page](https://antigravity.google/docs/cli/gcli-migration): opened, but only site navigation was extracted. Antigravity CLI is not covered here.
- [agentskills.io client list](https://agentskills.io/clients): the text version contains no product names, so we give no adoption count.
- Copilot local sandbox concept page: the address we tried returned 404.
- Found but not opened: "A Framework for Evaluating Agentic Skills at Scale" (arXiv 2606.17819), LH-Bench (arXiv 2603.22744), SkillHarm (arXiv 2606.02540).
- Third-party articles that compare harnesses were seen only in search results and not used.
- The exact date of the Cursor name change comes only from secondary sites, so it is not stated.
