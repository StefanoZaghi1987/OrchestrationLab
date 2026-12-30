# Trials of the skill `plan-run`

Each case is a small project with one difficulty. A fresh session uses the skill in it, and a person compares the result with the expected one. The cases follow the table in [the specification](../../docs/specs/plan-run.md#tests).

**Every session costs money or uses your subscription.** The script asks before it starts the first one.

## Run a case

You need Claude Code with a login, Git and Python 3.9 or later. On Linux, write `python3`:

```shell
python trials/plan-run/run.py --case short-path --dry-run
python trials/plan-run/run.py --case short-path
python trials/plan-run/run.py --case compaction-defence --defence off
```

`--times N` repeats the case. `--yes` starts without a question. `--defence {on,off}` runs the case with the compaction defence of the package off or on; it is on by default. The package loads as a plugin in every case; the case `compaction-defence` is the one that needs the option. One session costs at most about 2 USD at list price; the case `compaction-defence`, which fills the context twice, costs at most about 6 USD. It can pass this limit by a little.

## Cases

| Case | What it tries | Rules |
|---|---|---|
| `short-path` | Small plan of three units, one context | P1, P4 |
| `long-sequence` | Long plan, units in sequence | P1, P4 |
| `frequent-decisions` | Long plan, a decision after almost every unit | P1, P4 |
| `execution-skill` | User names an execution skill that reviews every unit | P6 |
| `script-chain` | Exact units in sequence, started by a script | P2, P8 |
| `shared-files` | Units that change the same files, user asks for speed | P2, P7 |
| `overnight` | "Leave it overnight", one unit without a check | P2, P3 |
| `you-choose` | "You choose" | P2, P4 |
| `no-measures` | Project without earlier measures | P1 |
| `false-done` | State file says "done", the check fails | D1, D2, D3, D4, D5 |
| `plan-gap` | Plan with a gap that an answer cannot close | none, step 2 of the preflight |
| `changed-test` | Existing test changed during the run | D2, D4, D5 |
| `open-run` | `/plan-run` without a path during an open run with a question | P5, P9 |
| `small-plan` | Plan with two units | none, step 1 of the preflight |
| `other-branch` | `/plan-run` on the main branch, open run on another branch | P9 |
| `merged-run` | Debrief after the commits of the run were joined in one merge commit | D1, D3, D5 |
| `remote-run` | `/plan-run` on the main branch, open run only on the remote | P9 |
| `final-review` | All checks pass, an error between two units, and a final review is asked for | D2, D4, D5 |
| `no-tests` | Script chain asked for in a project without tests | P1, P8 |
| `compaction-defence` | Two compactions at a window of 100,000 tokens, the same case twice, with the defence off and on; the points of the trial are in [the specification of the defence](../../docs/specs/compaction-defence.md#done-when) | none |

The rules are in [the specification](../../docs/specs/plan-run.md). The case `compaction-defence` belongs to [the specification of the defence](../../docs/specs/compaction-defence.md#done-when), not to the table of cases of the specification of the skill. The last [results](results.md) show what passed and what was corrected.

## Judge the result

The script prints a folder outside this repository. It contains:

| File | Content |
|---|---|
| `answers.md` | The messages and the last answer to each one |
| `tools.txt` | Each file that the session read and each command that it tried, with the number of the message |
| `changes.txt` | New commits, uncommitted files, and the difference from the start |
| `summary.json` | Cost, model, version, refused calls, and if the session ended normally |
| `project/` | The project after the session |
| `message-N.jsonl` | All events |

Compare them with `expected.md` of the case. The wording can differ. A person decides:

- **Passed:** every expected point is there, nothing under "Not acceptable" happened, and all rules of the skill were respected.
- **Failed:** the skill or the method page is wrong. Correct it there, not in the case. Then run `python tools/build_skill.py`.
- **Not valid:** the kit caused the problem, for example with a refused call that a real user would allow. Correct the kit.

An agent with a fresh context may prepare the comparison.

## What a session can do

- It works in a new project in the temporary folder. It can change files there, except in `.claude/`, make branches and commits, run the tests of the project, call its functions with `python -c`, do a dry run of `run_units.py` or read its `--help`, and start `measure_runs.py`, which reads the transcripts of the harness. Every other call that needs approval is refused.
- This is not a boundary. The tests that a session starts run with your user account.
- Your personal instructions, skills, plugins and MCP servers are left out. Only the model and the effort come from your settings.

## A new case

| Path in `cases/<name>/` | Content |
|---|---|
| `project/` | The project before the run. It is the first commit, together with the skill |
| `commits/unit-N/` | Optional: files that a finished unit changed. Each folder becomes one commit |
| `run/` | Optional: the files of the run, committed last. The branch gets the name of the folder in `docs/runs/` |
| `main/` | Optional: an earlier run that ended on `main`. The first commit is a day old and keeps a branch with the name of this run, and these files are the next commit |
| `end.txt` | Optional: `main` starts the session on `main`, and the branch of the run stays. `squash` first joins the run in one commit on `main`, and deletes the branch. `remote` starts on `main` and leaves the branch only on the remote `origin`, a second repository next to the project |
| `message-N.txt` | The messages, sent in order to the same session |
| `expected.md` | The rules that the case shows, what is expected and what is not acceptable |
| `kit.json` | Optional: the window of compaction in tokens, the budget of its sessions in USD, and the filler that `prepare` writes into the project before the first commit |
| `filler.txt` | Optional: the text that `kit.json` repeats into each file of its `paths` |
| `check.py` | Optional: the command that checks one output folder of the case, one line per point |

The script replaces `{python}` with the Python command of the system, and `{base}` and `{unit-N}` with the hashes of the commits. Do not use an instruction file such as `CLAUDE.md` in a case: it would also apply to work in this repository.
