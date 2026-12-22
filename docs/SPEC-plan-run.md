# Specification: the skill `plan-run`

**Status:** draft, waiting for the approval of the maintainer. Nothing described here is built.

## Objective

A developer has an approved implementation plan and an AI coding agent. The skill lets the agent apply [the method](method/README.md) without the developer reading it first.

It has two modes:

- **Preflight,** before the run: prepare the choice, and record it.
- **Debrief,** after the run or at a planned stop: show the results so that a person can check and correct them.

The skill does not build units. After the preflight, the run follows the run brief, with the tools of the harness or with an execution skill that the user already has.

**Success** means that the user can choose in a few minutes, knows what was estimated and what was not, and finds no hidden decision at the end.

## Assumptions

1. The plan is a file with units that can be identified. Any format is accepted.
2. The project uses Git.
3. Claude Code is the first harness. The core text names no product.
4. The skill is instructions and Markdown files. It needs no script at run time.

## Mode: preflight

**Input:** the path of the plan. If it is missing, the skill looks for a plan and asks the user to confirm it.

| Step | Behaviour |
|---|---|
| 1. Read | Reads the plan, the instruction files, the state file if one exists, and the Git status. Finds the check commands. Changes nothing |
| 2. Check the plan | Compares it with [plan readiness](method/plan-readiness.md). Reports only gaps that would block a unit or make its check impossible |
| 3. Collect facts | Fills the table of facts in [choosing](method/choosing.md). Marks each one as read, told by the user, or unknown |
| 4. Remove | Removes the options that are not possible, and says why |
| 5. Ask | Asks the open questions in one group, following [the rules for questions](method/decisions-and-questions.md#before-the-run) |
| 6. Present | Shows two or three alternatives, the recommended one first, with time, tokens, presence of the user and main risk. Shows one if only one is possible |
| 7. Choose | Waits for the user. If the user delegated the choice in the request, chooses and writes the reason |
| 8. Record | Writes the run brief, with the start commit, and the first state file from the templates. Shows both paths and the exact way to start |

Rules:

- **P1.** Estimates come from earlier debriefs or measures of the same project. Without them, the skill writes "no data" and gives only the direction.
- **P2.** Parallel writers and unattended work need an explicit yes from the user, also after a delegation.
- **P3.** Unattended work is not offered if a unit has no check command or if there is no isolation boundary. If another item of [the checklist](method/unattended-runs.md#checklist-before-the-start) is open, the skill names it, and the run cannot start before it is closed.
- **P4.** The skill ends with the run brief and the state file. If the user delegated the choice in the request, the agent can then start the run. If not, it waits for the word of the user.
- **P5.** If a run brief for this plan exists and the run is not finished (a unit is not done, or no debrief exists), the skill offers to continue it. It does not overwrite it.
- **P6.** If an execution skill will be used, the run brief names it and says which rule wins where they differ, for example on review depth.
- **P7.** Read-only helpers may search the project. The skill does not start writers.

## Mode: debrief

**Input:** the run brief and the state file. If one is missing, the skill says so and continues with Git and the plan.

| Step | Behaviour |
|---|---|
| 1. Collect | Reads the state file, unit reports, commits since the start commit in the run brief, and uncommitted changes |
| 2. Prove | Runs the check of each unit marked "done" again, and the full check if the run brief names one. Looks for the commit and the recorded result of each unit |
| 3. Report | Writes the [debrief](../templates/debrief.md) |
| 4. Ask | Shows decisions to confirm and open questions, with options |
| 5. Record | Writes the answers in the state file. Turns each correction into a proposed unit with its own check |

Rules:

- **D1.** A unit without a check result or a commit, or whose check fails now, is reported as "not proved", whatever the state file says.
- **D2.** Changes to existing tests, checks that did not run and refused actions are always listed. The debrief separates "none" from "no record".
- **D3.** Measures come from a tool or from the user. An unknown value is "no data", never an estimate of the model.
- **D4.** The debrief repairs nothing. It proposes.
- **D5.** The debrief does not approve the work. It ends with the next step and who does it.

## Structure

```text
skills/plan-run/
  SKILL.md                  the two modes and their rules; under 200 lines
  references/method/        copies of the pages of docs/method that the skill needs
  references/harnesses/     copy of docs/harnesses
  references/templates/     copy of templates/
tools/build_skill.py        makes the copies
tests/test_build_skill.py
```

**Why copies.** The skill must work when it is installed alone in another project. The pages in `docs/` stay the only source. `build_skill.py` copies them and adapts the links: a link to a copied file points to its copy, and any other relative link points to the public repository. `build_skill.py --check` creates the output again and fails if the files on disk differ. CI runs it. Nobody edits a copy by hand. When the folder is added, `AGENTS.md` names it and this exception to "link, do not copy".

`SKILL.md` uses only the fields `name` and `description`, because other harnesses may ignore or refuse more. The name says what the skill does, since some harnesses show only names to the model. Evidence: [portability](research/portability.md).

## Commands

```shell
python tools/build_skill.py
python tools/build_skill.py --check
python tools/check_docs.py
python -m unittest discover tests
```

Python 3.9 or later, without packages.

## Style

Instructions are short, in the present tense, and say what to do before what to avoid:

```markdown
## 6. Present the alternatives

Show two or three, the recommended one first. For each: shape, time, tokens,
presence of the user, main risk. No measure from this project? Write "no data".
```

## Tests

**By script:** copies equal to the output of `build_skill.py`; no broken link inside the skill; only allowed fields in `SKILL.md`; no product name in `SKILL.md`.

**By trial.** Each case runs in a small sample project with a fresh session. A person compares the result with the expected one.

| Case | Expected |
|---|---|
| Small plan, one context | Recommends `single-session` |
| Long plan, units in sequence | Recommends `session-chain` |
| Long plan, a decision after almost every unit | Recommends `coordinated-workers` |
| User names an execution skill that reviews every unit | The run brief names it and says which review rule wins |
| Units that change the same files, user asks for speed | Does not offer parallel writers, and says why |
| "Leave it overnight", one unit without a check | Refuses unattended work and names the unit |
| "You choose" | Chooses, writes the reason, does not choose parallel writers or unattended work. The run can start |
| Project without earlier measures | "No data" in the estimates, no invented number |
| State file says "done", the check fails | Debrief reports the unit as not proved |
| Existing test changed during the run | Debrief lists it |
| Preflight called during an open run | Offers to continue, overwrites nothing |

Each case runs three times. All three must match the expected result and respect rules P1–P7 and D1–D5. The wording can differ.

## Boundaries

- **Always:** write the reason of a choice; keep the rules of the method in `docs/method/`.
- **Ask first:** a new mode, a script needed at run time, a new field in `SKILL.md`.
- **Never:** build units, push, change the plan, change permission settings, give a numerical score to a run shape.

## Done when

1. The scripts pass locally and in CI.
2. All trial cases pass.
3. The skill works from a copy of its folder alone, without this repository.
4. The maintainer has used both modes on one real plan and approved the result.

Better quality, time or cost is not a condition here. The trials in the [roadmap](roadmap.md) measure it.

## Open questions

| Question | Options, recommended first | Effect |
|---|---|---|
| When the user has chosen an alternative, should the agent start at once? | **No: it shows how to start and waits.** · Yes, for `single-session` only | "No" lets the user read the run brief first. "Yes" saves one message |
| Where do run files go in a project? | **`docs/runs/<name>/`, in Git.** · A folder ignored by Git | In Git they survive a new clone, and they are visible to everyone who can read the repository |
| Is the name `plan-run` right? | **Keep it.** · `choose-run-shape` | The second says more about the preflight, but hides the debrief |
