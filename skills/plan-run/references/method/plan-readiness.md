# Plan readiness

A weak plan makes every run shape fail. But review can also cost more than it gives. This page describes a light process that finds the problems that matter.

## What a ready plan contains

- [ ] The goal, and what is **not** included.
- [ ] Units with an ID, an order and their dependencies.
- [ ] For each unit: the behaviour to reach, the files it touches, and a check that a command can run.
- [ ] Exact interfaces between units: names, types, formats, errors.
- [ ] A link from each requirement to a unit and to its check.
- [ ] General rules that hold for every unit, or that name their exceptions.
- [ ] No open decision that could change a unit. Open points are listed as questions.

**Detail interfaces and checks, not code.** Vague interfaces cause conflicts between units. Code written in a plan is a second copy that nobody runs.

A unit has a good size when it fits one context and has a check of its own. Join steps that cannot be checked alone. Split a unit that mixes independent results.

## The process

1. **Clarify first.** The agent reads the code, then asks only what the code cannot answer. The answers go into the specification or the plan. In studies, questions asked **before** coding helped much more than questions mixed with coding.
2. **Let a script check the form.** Links, file paths (they exist, or are marked "new"), unique IDs, circular dependencies, requirements without a unit, units without a check, and files shared by parallel units.
3. **One review with a fresh context,** against the real code. Ask only for problems that would cause wrong behaviour, a blocked unit or an impossible check. Each finding needs a place and a consequence. "No problems found" is a valid answer.
4. **A person reads** the goal, limits, decisions, interfaces and acceptance checks, and judges the findings. This part cannot be delegated: it decides what the system should do.
5. **Repair with small edits.** Read the difference, then run the script again. Do not let an agent rewrite the whole document: long delegated edits damage content.
6. **Stop.**

## When to review again

Only if a repair changed a decision, an interface or a dependency. Then review that change and every part that refers to it, once.

Later rounds find a few real problems and many false ones. They feel safe, but they are often the slowest part of the preparation. Stop when new findings are small, repeated or change no decision.

## How deep

| Risk | Review |
|---|---|
| Small, clear, easy to undo | Script and a quick read |
| Normal change with several units | The process above |
| Security, data migration, public interface, or many parallel units | Two reviewers with different subjects, at the same time, and one combined repair |

## Learn if it was enough

During the run, count the questions, blocked units and wrong assumptions that the plan could have avoided. Many of them mean too little review. None, after several rounds of review, may mean too much. The [debrief](decisions-and-questions.md#the-debrief) is the place to notice it.

## Evidence

[Reviewing specifications and plans](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/reviewing-specs-and-plans.md). The harm of missing information is well supported. The right amount of review is not: no controlled study was found on full plans for long work in existing code, so the process is a judgement. The popular claim that a late repair costs "100 times more" is not reliable, and this page does not use it.
