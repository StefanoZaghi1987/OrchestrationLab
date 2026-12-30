# What changes in orchestration when the harness uses models from another provider, or when different roles use different models?

Researched: 2026-12-22. Reference version: Claude Code 2.1.355.

## Short answer

The shape of the work stays the same; safety features, limits and costs change. Anthropic does not support running Claude Code on non-Claude models, and auto mode lists only Claude models, so unattended runs need a new check. The best-supported role split is a strong model that leads and writes the code, with cheaper models that explore and run tests. Evidence for cheap implementers is mixed, and for cheap reviewers it is weak or negative. Confidence is high for documented behaviour and moderate for role choice: the studies use benchmarks, not long plans in private code bases.

A **gateway** is a server between harness and model. An **alias** is a short model name such as `opus`.

## Findings

### 1. Another provider is possible, but not supported (documented)

Any gateway with a supported API format can connect, but Anthropic "doesn't support routing Claude Code to non-Claude models through any gateway" [S1].

| Setting | Use |
|---|---|
| `ANTHROPIC_BASE_URL` | Where requests go [S2] |
| `ANTHROPIC_AUTH_TOKEN` or `ANTHROPIC_API_KEY` | Credential [S2] |
| `ANTHROPIC_DEFAULT_OPUS_MODEL`; same for `SONNET`, `HAIKU`, `FABLE` | Model behind each alias [S3] |
| `CLAUDE_CODE_SUBAGENT_MODEL` | Subagents with no other choice; not Explore or Plan [S4] |

**Trap:** with only the base URL set, a saved claude.ai login stays the active credential for that address [S1]. Always set both (inference).

### 2. Some features need a Claude login or model (documented)

| Feature | With another provider's endpoint |
|---|---|
| Remote Control | Off [S2] |
| Cloud sessions | Need a Claude subscription; outside a gateway setup [S2][S5] |
| Auto mode | Any provider, but only Claude models are listed. An unsupported model starts in Manual [S6] |
| `/goal` evaluator | Runs on the model behind `haiku`, which also does background tasks [S7] |
| Workflows | Can still run [S1] |
| Prompt caching | Depends on the gateway. If it removes the cache markers, the whole history is billed as new input every turn [S8] |

For auto mode, the gateway must also pass the safety-check fields through unchanged. Otherwise actions can need approval, or be denied in `-p` [S9]. See [unattended runs](unattended-runs.md).

### 3. An unknown model ID gets an assumed window of 1M tokens (documented)

This is the default since 2.1.323 [S10]. Compaction follows the *assumed* window, not the 400K default of current Claude models [S3]. If the real window is 200K, requests can fail before compaction starts (inference).

- Real window of 1M: add `[1m]` to the ID.
- Other size: set `CLAUDE_CODE_MAX_CONTEXT_TOKENS`, without `[1m]`. With the suffix, a smaller value is ignored unless `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` is set.
- Earlier compaction: set `CLAUDE_CODE_AUTO_COMPACT_WINDOW` [S3].
- In `-p` runs, stderr shows `[claude-code:unrecognized_model]` [S11].

### 4. Keep provider settings in one launcher (inference from documented rules)

User settings apply to all projects and win over shell variables [S2]. A file passed with `--settings` applies to one session and overrides user and project files [S12]. Put the base URL, credential, alias mappings, window sizes and timeout there. Never commit the credential. Shell variables do not reliably reach background sessions [S2].

One session has one base URL. Roles on different *providers* need a gateway that routes by model name, or separate processes.

### 5. Example: Z.AI with GLM models (provider documentation, read 2026-12-22)

- **Models:** the coding plan allows GLM-5.4, GLM-5.3 and GLM-5.3-Flash [S14]. The setup page gives Flash as the default for all aliases, but its manual example maps `opus` and `sonnet` to `glm-5.4[1m]` [S13]. Set them explicitly, in the launcher file: the provider's script edits the user settings [S13].
- **Context:** 1M tokens for GLM-5.4 [S15]. The provider recommends a 1,000,000 compaction window [S16], so compaction comes late.
- **Effort:** `medium` becomes `high`; `xhigh` becomes `max` [S16].
- **Caching:** automatic; no lifetime found [S17]. Cached input costs about 19% of normal input on GLM-5.4 [S18], against 5% on Opus 5.6 [S19].
- **Usage:** credits per 5 hours and per week: Lite 2,000 / 10,000; Pro 12,000 / 60,000; Max 28,000 / 140,000. Off-peak use costs half [S20].
- **Concurrency:** no fixed number; it changes with load. The advice is one project on Lite, one or two on Pro, two or more on Max [S21].

### 6. A cheap explorer has the best evidence (moderate)

- **Delegent** keeps a frontier model as leader in Claude Code and sends subagent calls to a small model. On 50 DeepSWE tasks, GPT-6.1-Sol solved 29 alone and 29 with a 27B helper. Total cost fell to 38%, but median time rose from 25 to 38 minutes. With Opus 5.5 as leader, its cost fell only to 69%. Without delegation instructions, a 2B helper cut solved tasks to 22 [S22]. Authors' own tool.
- **FastContext** trained small explorers: GPT-5.4 rose from 46.0% to 51.5% on 200 SWE-bench Pro tasks [S23]. An ordinary cheap model may do worse.

### 7. A cheap implementer is uncertain (conflicting)

- **For:** Sonnet 4.6 directing GPT-5-mini solved 62% of 200 SWE-bench Lite tasks; Sonnet alone solved 60%. A weak director did not help a weak worker [S24].
- **Depends on the pair:** on SWE-bench Lite, one planner and executor pair beat its budget baseline by 44 points; another lost 36 [S25].
- **Against:** under a GPT-5.6 Sol leader, cheap implementers scored below Sol alone and cost more. Cheap workers paid off only in discovery before coding [S26]. These tasks rebuild programs from nothing.
- **Against:** on 135 short tasks, Opus 5.5 as coder with Haiku 5.5 as planner and reviewer cost 1.27 times one Opus call and scored 8.1 points lower [S27].

### 8. A different reviewer model adds coverage, not proven superiority (weak)

In 900 reviews, a strong model from another developer was not significantly better than a fresh session of the same model, and scored lower on code. One review of each kind found 56.7% of planted errors; two same-model reviews found 42.7%. A lightweight outside reviewer gave no advantage [S28]. One author, and some records he calls unverified. See [verification](verification.md).

### 9. Hand-over between models depends on direction (moderate to strong)

The lead arXiv 2608.24358 is relevant: 58,000 runs on SWE-bench Verified, by AWS authors [S29]. Both options below keep the edited files.

| Hand-over | Full history | Files only |
|---|---:|---:|
| Haiku 4.5 to Opus 4.7 | 69.2%, $1.61 | 72.4%, $0.81 |
| GPT-5.6 Luna to Sol | 67.5%, $0.36 | 79.7%, $0.50 |
| Opus 4.7 to Haiku 4.5 | 65.6%, $0.51 | 60.9%, $0.59 |
| GPT-5.6 Sol to Luna | 81.0%, $0.41 | 75.4%, $0.43 |

- **Weak to strong:** drop the history. For Claude, restarting from zero with Opus was better still: 79.2% for $0.90, wasted work included.
- **Strong to weak:** pass the reasoning on. A summary by the strong model worked about as well as full history.

Limits: single bug fixes, switched in mid-task. Planned hand-over between phases was not tested.

### 10. Switching inside one session loses the cache (documented; example calculated by us)

Each model has its own cache [S8]. With 300K tokens, re-reading on Opus 5.6 costs $0.06; moving to Sonnet 5.6 costs $0.75 to write a new five-minute cache (prices: [S19]). If each request adds 1.5K input and 1.5K output tokens, the move pays back after about 14 requests. A subagent has its own cache and avoids this [S8]. See [context boundary](context-boundary.md).

### 11. Check the exact product's terms before sending code (documented; not legal advice)

For Z.AI:

- **Training:** API services and business, team or enterprise plans exclude training on content, except for safety, abuse prevention and support. Consumer services may train on inputs, with an opt-out [S30]. The Team plan says no training by default [S31]. I found no text that places the *individual* coding plan in either group. Ask in writing.
- **Location and retention:** generally Singapore; no fixed number of days for API content. Zero retention needs a separate agreement [S30].
- **Use:** the coding plan is for one natural person, in supported tools only; "SDK-based access" is named as unsupported [S32]. Claude Code is supported [S33]. Ask about scripted runs (inference).
- **Content:** use in the United States excludes export-controlled and health data. Developing competing models is forbidden [S34].

For any provider, also check client contracts, subprocessors and gateway logs (inference).

## What this means for choosing a run shape

All points are inference.

**Same with any model:** a written plan, small verifiable units, state in files and git, checks run by scripts, a fresh reviewer, one writer per folder, limits on retries and spending.

**Measure again:** unit size, useful context length, tool-call reliability, obedience to limits, effort level, reviewer hits and false alarms, parallel capacity, cache hit rate, and time and cost per *accepted* unit.

**Defaults:**

1. Start with one strong model for all roles, as the baseline.
2. First move exploration and test runs to a cheaper model.
3. Use a cheaper implementer only for exact, well-tested units.
4. Keep the coordinator and final reviewer strong. A second provider adds a review; it does not replace one.
5. Change model between units, through files and a note. After a weak model fails, pass files and test results, not the conversation.
6. With a non-Claude model, do not build an overnight run on auto mode. Use isolation and explicit allow rules.

## Disagreements and limits

- Cheap workers help in S22 and S24, but cheap implementers hurt in S26. Who writes the final code may explain part of this (inference).
- S27 finds more saving in choosing a model per *task* than per *role*, but its automatic router lost 22.5 points.
- Most studies are preprints testing their authors' own design. I found no independent test of GLM in current Claude Code.

## To test ourselves

1. Does auto mode start with a non-Claude ID, also in `-p`?
2. Do subagents, Explore, background sessions and `/goal` reach the intended model? Check the provider's usage log.
3. On five units, compare all-strong with a cheap explorer: accepted units, rework, time, cost.
4. On the same diffs, compare same-model and other-provider reviews.
5. How many parallel subagents run before rate limits appear?

## Sources

All read on 2026-12-22. "Parts" means that relevant sections were searched, not the whole text.

| ID | Source and link | Date or version | How read (raw text / summary) | Type |
|---|---|---|---|---|
| S1 | [Other LLM gateways](https://code.claude.com/docs/en/llm-gateway.md) | Live | Raw text | Official docs |
| S2 | [Connect to an LLM gateway](https://code.claude.com/docs/en/llm-gateway-connect.md) | Live | Raw text, most | Official docs |
| S3 | [Model configuration](https://code.claude.com/docs/en/model-config.md) | Live | Raw text, parts | Official docs |
| S4 | [Subagents](https://code.claude.com/docs/en/sub-agents.md) | Live | Raw text, parts | Official docs |
| S5 | [Feature availability](https://code.claude.com/docs/en/feature-availability.md) | Live | Raw text, parts | Official docs |
| S6 | [Permission modes](https://code.claude.com/docs/en/permission-modes.md) | Live | Raw text, parts | Official docs |
| S7 | [Goal](https://code.claude.com/docs/en/goal.md) | Live | Raw text, parts | Official docs |
| S8 | [Prompt caching](https://code.claude.com/docs/en/prompt-caching.md) | Live | Raw text, parts | Official docs |
| S9 | [Auto mode classifier charges](https://code.claude.com/docs/en/auto-mode-classifier-billing.md) | Live | Raw text, parts | Official docs |
| S10 | [Gateway compatibility guide](https://code.claude.com/docs/en/llm-gateway-protocol.md) | Live | Raw text, parts | Official docs |
| S11 | [Error reference](https://code.claude.com/docs/en/errors.md) | Live | Raw text, one section | Official docs |
| S12 | [CLI reference](https://code.claude.com/docs/en/cli-reference.md) and [Settings](https://code.claude.com/docs/en/settings.md) | Live | Raw text, parts | Official docs |
| S13 | [Z.AI: Claude Code](https://docs.z.ai/devpack/tool/claude.md) | Live | Raw text | Provider docs |
| S14 | [Z.AI: FAQ](https://docs.z.ai/devpack/faq.md) | Live | Raw text | Provider docs |
| S15 | [Z.AI: GLM-5.4](https://docs.z.ai/guides/llm/glm-5.4.md) | Live | Raw text, parts | Provider docs |
| S16 | [Z.AI: Switch models](https://docs.z.ai/devpack/latest-model.md) | Live | Raw text | Provider docs |
| S17 | [Z.AI: Context caching](https://docs.z.ai/guides/capabilities/cache.md) | Live | Raw text, parts | Provider docs |
| S18 | [Z.AI: Pricing](https://docs.z.ai/guides/overview/pricing.md) | Live | Raw text | Provider docs |
| S19 | [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing.md) | Live | Raw text, parts | Official docs |
| S20 | [Z.AI: Plan overview](https://docs.z.ai/devpack/overview.md) | Live | Raw text | Provider docs |
| S21 | [Z.AI: Usage policy](https://docs.z.ai/devpack/usage-policy.md) | Live | Raw text | Provider docs |
| S22 | [Delegent](https://arxiv.org/abs/2611.33098) | v1, Nov 2026 | Raw text, main parts | Preprint, own tool |
| S23 | [FastContext](https://arxiv.org/abs/2606.14066) | v1, Jun 2026 | Raw text, parts | Preprint, Microsoft and university, own models |
| S24 | [Can AI Models Direct Each Other?](https://arxiv.org/abs/2603.26458) | v1, Mar 2026 | Raw text, main parts | Preprint, one author, own tool |
| S25 | [Specialize Roles, Mix Deployments (AgentCARD)](https://arxiv.org/abs/2606.20629) | v1, Jun 2026 | Raw text, parts | Preprint, own benchmark method |
| S26 | [Scaling Inference-Time Compute with Teams of Coding Agents](https://arxiv.org/abs/2610.17471) | v1, Oct 2026 | Raw text, parts | Preprint, Cohere authors, own harness |
| S27 | [The Coordination Tax and the Heterogeneity Dividend](https://arxiv.org/abs/2610.37700) | v1, Oct 2026 | Raw text, parts | Preprint |
| S28 | [When Does a Second Model Help?](https://arxiv.org/abs/2610.01471) | v1, Oct 2026 | Raw text, main parts | Preprint, one author |
| S29 | [The Handoff Tax](https://arxiv.org/abs/2608.24358) | v1, Aug 2026 | Raw text, main parts | Preprint, AWS authors |
| S30 | [Z.AI: Privacy policy and data processing addendum](https://docs.z.ai/legal-agreement/privacy-policy.md) | Updated 5 Dec 2026 | Raw text, parts | Provider legal text |
| S31 | [Z.AI: Team plan](https://docs.z.ai/devpack/teamplan.md) | Live | Raw text, searched | Provider docs |
| S32 | [Z.AI: Subscription terms](https://docs.z.ai/legal-agreement/subscription-terms.md) | Live | Raw text, usage rules | Provider legal text |
| S33 | [Z.AI: Supported tools](https://docs.z.ai/devpack/tool/others.md) | Live | Raw text, searched | Provider docs |
| S34 | [Z.AI: Terms of use](https://docs.z.ai/legal-agreement/terms-of-use.md) | Live | Raw text, parts | Provider legal text |

## Not verified

- **Unreadable:** [Z.AI API rate limits](https://docs.z.ai/api-reference/rate-limit.md) returned only an application shell without the limits.
- **Downloaded, not used:** arXiv 2606.11976 (exploration by several small agents).
- **Found, not opened:** SWE-Explore (arXiv 2606.07297), DCAS (2608.06113), Timeout Cascades (2611.24324), a study of false alarms in model code review (2603.00539), and vendor or blog reports on model routing by Morph, Arize and Akita.
