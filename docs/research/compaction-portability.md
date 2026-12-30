# Which coding agents other than Claude Code let a script act at a compaction or at the start of a context?

Researched: 2026-12-29

Six agents were read: Codex CLI, Gemini CLI, OpenCode, Grok Build (called Cursor before), GitHub Copilot CLI and Windsurf. Nothing was tested. A research agent first read the pages, most of them through a model. A second agent read every page again as raw text on 2026-12-29, and the hooks page of Codex CLI was read here too. Each claim was confirmed, with one correction in OpenCode.

## Short answer

All six compact by themselves, and all six have a point where a script can add text at the start of a context. At the compaction itself they differ. Codex CLI is the closest to Claude Code: it has `PreCompact`, `PostCompact` and `SessionStart` with the source `compact`. OpenCode gives a plugin the conversation that is being summarised. Gemini CLI and Copilot CLI only announce the compaction, and neither can add text after it. No vendor says whether the event also runs when a subagent compacts. No vendor documents what it loads again by itself.

## Comparison

| Agent | Compacts by itself | Script before | Script after | Adds text at the start of a context |
|---|---|---|---|---|
| Codex CLI | Yes | `PreCompact`, can block | `PostCompact`, and `SessionStart` with `compact` | Yes, about 2,500 tokens by default |
| Gemini CLI | Yes | `PreCompress`, announces only | None found | Yes, with `SessionStart`, but not after a compression |
| OpenCode | Yes | Plugin hook `compaction`, can write the summary | The same hook | Yes, with the hook `context` |
| Grok Build | Yes | `preCompact`, observes only | Only in the terminal, and passive | Yes, in the desktop app, with `sessionStart` |
| Copilot CLI | Yes | `preCompact`, announces only | None found | Yes, with `sessionStart` |
| Windsurf | Yes | `PreCompact` | `PostCompaction` | Yes, with `SessionStart` |

## Findings

### 1. Codex CLI (documented, strong)

- The hooks are `PreCompact` and `PostCompact`, with the matchers `manual` and `auto`. `SessionStart` has the sources `startup`, `resume`, `clear`, `compact` and `fork` [D1].
- After a compaction, a `SessionStart` hook with `compact` runs before the next request of the model. Its output becomes context [D1].
- The output that the model sees is cut at about 2,500 tokens. A larger text is saved to a file, and only a preview is sent. `additionalContextLimit` raises the limit [D1].
- The setting `model_auto_compact_token_limit` sets the threshold [D2].
- The pages do not say whether these hooks run when a subagent compacts. One sentence speaks of a "root session" (inference: the main conversation only).

### 2. Gemini CLI (documented)

- `PreCompress` is "advisory only". It cannot block or change the compression, and it does not inject context [D3][D4].
- No event was found after a compression. `SessionStart` has the sources `startup`, `resume` and `clear`, and the reference says that `compact` is not supported [D4].
- The threshold is `model.compressionThreshold`, 0.5 by default [D5].

### 3. OpenCode (documented)

- A plugin hook named `compaction` receives the messages that are being summarised. It can set `result` and "record the compaction yourself and skip the model call" [D6].
- The hook `context` "runs for the agent loop, including tool-driven continuations". A plugin can add text there after a compaction [D6].
- `compaction.auto` and `compaction.buffer` set the automatic compaction [D7].
- Subagents are child sessions. That their compaction fires the hook is an inference.

### 4. Grok Build (documented)

- The desktop app has `preCompact` and `sessionStart`. The last one can add `additional_context` at the start of a conversation only [D9].
- The terminal has `PreCompact`, `PostCompact` and `SessionStart`, and all are passive: their output is ignored [D8].

### 5. GitHub Copilot CLI (documented)

- `preCompact` is "notification only". It hands over the path of the transcript, but nothing it returns is used [D10].
- `sessionStart` consumes `additionalContext` [D10].

### 6. Windsurf (documented, with a doubt)

The page of the hooks of Windsurf redirects to the documentation of Devin. There, `PreCompact`, `PostCompaction` and `SessionStart` exist, and `SessionStart` accepts `additionalContext`. The input of `PostCompaction` carries the summary of the compaction, and the documentation gives its use: "for re-injecting context that may have been lost during compaction" [D12]. Whether the older hooks of Windsurf still exist could not be verified.

## What this means for the method

- The method can describe the mechanism in a general form: before a compaction, keep what a summary loses; after it, show it again. Each harness needs its own adapter.
- Claude Code and Codex CLI document what is needed for the full form: an event after the compaction that adds context, and a path to read the conversation. The details for Claude Code are in [compaction hooks](compaction-hooks.md).
- On Gemini CLI and Copilot CLI, a script can save state before the compaction but cannot show it after. There the written rule stays: read the run brief and the state file again.
- No harness documents the case of a subagent. So a defence for workers cannot rely on a documented behaviour, on any of these agents.

## Disagreements and limits

- The names differ for the same idea, and so does what each event can do.
- Only Codex CLI documents a limit on the text that is added, and only Codex CLI and OpenCode document reading the conversation at the compaction.
- No vendor documents what it loads again after a compaction.
- Every page was read as raw text by a second agent, and [D1] also here. A page can change after that.

## To test ourselves

1. Codex CLI: a `SessionStart` hook with `compact` that prints a state file, with and without a subagent.
2. OpenCode: a plugin hook `compaction` that puts messages back.

## Sources

| ID | Source | Date or version | How it was read |
|---|---|---|---|
| D1 | [Codex CLI hooks](https://learn.chatgpt.com/docs/hooks) | Read on 2026-12-29 | Raw text. The names of the events and the sources of `SessionStart` were read here. The rest was extracted by a research agent |
| D2 | [Codex config.schema.json](https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json) | Branch `main` | Raw text, in three parts, by a research agent |
| D3 | [Gemini CLI hooks overview](https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/index.md) | Branch `main` | Raw text, by a research agent |
| D4 | [Gemini CLI hooks reference](https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/reference.md) | Branch `main` | Raw text, read again by a second agent |
| D5 | [Gemini CLI settings](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/settings.md) | Branch `main` | Raw text, extracted by a model |
| D6 | [OpenCode server plugins](https://opencode.ai/docs/build/plugins/server/) | V2 documentation | Raw text, by a research agent |
| D7 | [OpenCode config](https://opencode.ai/docs/config/) | V2 documentation | Raw text, read again by a second agent |
| D8 | [Grok Build, hooks of the terminal](https://docs.grok.com/build/features/hooks) | Read on 2026-12-29 | Raw text, read again by a second agent |
| D9 | [Grok Build, hooks of the Agents Window](https://docs.grok.com/build/agents-window/hooks) | Page dated 2026-12-09 | Raw text, by a research agent |
| D10 | [Copilot hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference) | Read on 2026-12-29 | Raw text, read again by a second agent |
| D12 | [Devin hooks overview](https://docs.devin.ai/cli/extensibility/hooks/overview.md), reached from the address of the Windsurf hooks | Read on 2026-12-29 | Redirect observed. Then raw text, read by a second agent |

## Not verified

- Whether an event of the compaction also runs for a subagent, on any of the six agents.
- What each agent loads again by itself after a compaction.
- A threshold or an off switch for Grok Build, Copilot CLI and Devin. An off switch for Gemini CLI.
- The fields that the hooks `PreCompact` and `PostCompaction` of Devin accept and return.
- Whether the older hooks of Windsurf still work.
- The current version numbers of Grok Build, Copilot CLI and Devin.
- Whether Codex CLI has no off switch for the automatic compaction: the schema was read in three parts, not searched as one file.
