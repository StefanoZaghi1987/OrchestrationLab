# Models

Start with one strong model for every role. It is the simplest setup, and it is the baseline for any comparison. Change it for a clear or measured reason.

## Which role can use a cheaper model

| Role | Cheaper model? | Why |
|---|---|---|
| Explorer: finds files, reads, summarises | **First candidate** | Best evidence. It cuts cost, but the run can become slower |
| Test runner: runs commands, reports results | Good candidate | The result is a fact. This is a judgement |
| Worker: builds one unit | Only for exact, well-tested units | Studies disagree. Repairs can cost more than the saving |
| Coordinator | No | Its mistakes reach every unit |
| Reviewer | No, not as the only one | A weak reviewer can make good code worse |

A **second model of similar strength** can find other errors than the first. It adds a review and does not replace one.

Measure the cost of a **verified unit**, not the price of a token. A cheap model that needs three repairs is not cheap.

## Changing model during a run

- **Change between units,** through the files and a short note. A change inside a session loses the prompt cache, and the new model reads everything again at full price.
- **After a weaker model failed,** give the stronger one the files and the test results, not the conversation. The old history leads it down the same path.
- **From a stronger to a weaker model,** pass on the reasoning too: a summary with decisions and next steps.

## Another provider

A harness can often reach models of another provider through a gateway. The method stays the same: units, checks, state on disk, one writer. These things change, so check them before a long run:

| Check | Why |
|---|---|
| Does the harness vendor support it? | Features can fail without a clear message |
| The real context window | The harness may assume a larger one, and requests then fail before compaction |
| Automatic permission check | It may not exist for this model. Do not build an unattended run on it |
| Prompt cache: does it work, and for how long? | Without it, each request pays for the whole history |
| Usage limits and parallel requests | They decide how many agents can work |
| Which model does each helper use? | Small tasks and judges may use a different one |
| Terms for the exact product | Training on your content, location, retention, allowed use |

Keep the settings of a provider in the script or file that starts that session, not in the settings of the user. Otherwise they also change your other sessions. Never commit the credential.

Then measure again: size of units, useful context length, obedience to limits, quality of reviews. Results from one model do not transfer to another.

The settings for Claude Code are in [its page](../harnesses/claude-code.md#other-models-and-providers).

## Evidence

[Model choice and gateways](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/model-choice-and-gateways.md), [verification](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/verification.md). Most studies are benchmarks with short tasks. No independent test was found of roles with mixed models on long work in existing code.
