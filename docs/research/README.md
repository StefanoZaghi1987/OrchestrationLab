# Research notes

These notes are the source base for the method in this repository. Each note answers one question, from primary sources where they exist, and states how strong each finding is. They describe evidence, not rules: the rules are in [the method](../method/README.md).

Researched: 2026-12-22 and 2026-12-29. Reference version for Claude Code facts: 2.1.355, and 2.1.358 for the notes on compaction and state. Tool limits, prices and defaults change often, so check them again before relying on a number.

## Notes

| Question | Note | Short answer |
|---|---|---|
| Which methods exist, and how do they combine? | [modern-methods.md](modern-methods.md) | Three run shapes cover them: one continuous session, a chain of fresh sessions, a coordinator with workers. Parallel work and review are options added to a shape. |
| When should a context end? | [context-boundary.md](context-boundary.md) | At a finished, verified unit, with its state on disk. No token threshold per role is supported by evidence. |
| Who or what continues the work? | [continuation.md](continuation.md) | Any continuer can start the next unit, but a command result should decide that the last one is finished. |
| When does independent verification pay back? | [verification.md](verification.md) | Script checks after every unit that others build on; one independent review by risk; more rounds only for a reproduced failure. |
| When does parallel work save time? | [parallel-work.md](parallel-work.md) | Only sometimes. It should be a deliberate choice with nine conditions. |
| What does an unattended run need? | [unattended-runs.md](unattended-runs.md) | No waiting for approval, an outer boundary, a plan for usage limits, state on disk, a report that can be checked. |
| What is portable across harnesses? | [portability.md](portability.md) | The method is. Delegation, blocking, resuming and isolation need an adapter. |
| Which built-in mechanisms are useful? | [claude-code-mechanisms.md](claude-code-mechanisms.md) | Plan file, commits, a fresh context per phase, a Stop hook with real checks, a separate reviewer. |
| Which external tools add something? | [external-tools.md](external-tools.md) | None earns "adopt". Durable task state is the clearest gap, and a plan file in git may fill it. |
| Where does each fact live, and how does work recover? | [state-and-recovery.md](state-and-recovery.md) | One home on disk for each fact. Recover from files, Git and a repeated check. Layers of coordinators recover worst. |
| How much review do a specification and a plan need? | [reviewing-specs-and-plans.md](reviewing-specs-and-plans.md) | Ask before coding, let scripts check the form, then one fresh review. Later rounds are mostly noise. |
| What changes with other models or providers? | [model-choice-and-gateways.md](model-choice-and-gateways.md) | The method stays; safety functions, limits and costs change. Cheap explorers have the best evidence, cheap implementers are uncertain. |
| What breaks between Windows and WSL? | [windows-and-wsl.md](windows-and-wsl.md) | Absolute paths, worktrees and everything in the home folder. Use one clone for each system and pass the work as commits. |
| How can runs be measured and compared? | [measuring-runs.md](measuring-runs.md) | Cost per verified unit, human time and later defects. Three to five jobs show only large differences. |
| What is Ubuntu Workshop, and can it be the boundary of an unattended run? | [ubuntu-workshop.md](ubuntu-workshop.md) | No. A workshop mounts the project folder in write mode, leaves the outbound network open and gives one user sudo without a password. Its security policy advises a separate clone for an agent that works unattended. |
| Which container engines can run the boundary of `run_isolated.py`, and what differs between them? | [container-engines.md](container-engines.md) | Docker and Podman document the flags of the boundary and the same exit codes, and both document `cp` from a stopped container. nerdctl documents the same flags, with two gaps for this use: `cp` only for a running container, and `logs` only for containers started detached; it documents no remote client. Remote use is documented for Docker and Podman. |
| Which LXD commands does the `lxd` engine need, and which points are still not verified? | [lxd.md](lxd.md) | An engine on LXD would use only documented commands. Three points stay open: `iptables` in a container without privileges, LXD inside WSL2, and whether a process that the command left behind goes on in the instance. LXD does not start OCI images. |
| What can a script do before and after a compaction in Claude Code, also when a subagent compacts? | [compaction-hooks.md](compaction-hooks.md) | Four things: guide the summary, read it, add text to the new context, and with the module API change the new conversation itself. The events also run when a subagent compacts. Claude Code loads again its instruction files, not the first request. |
| How well does putting state back after a compaction work? | [compaction-restore.md](compaction-restore.md) | It is the best-supported remedy. A summary keeps 17% of the constraints added during a session; putting them back gives 93–96% compliance. A note on disk that is not put back does not beat a plain summary. No study measures the exact mechanism. |
| Which coding agents other than Claude Code let a script act at a compaction? | [compaction-portability.md](compaction-portability.md) | Only Codex CLI documents events like those of Claude Code. Gemini CLI and Copilot CLI announce a compaction and cannot add text after it. None documents the case of a subagent. |
| How should the state of long work be written to disk, so that an agent can continue from it? | [state-writing.md](state-writing.md) | A short note with fixed fields, overwritten after each unit, with Git as the record. Best supported: the exact next action, rules kept whole, decisions with reasons, open questions marked open, the check command with its result and the commit. An old note does harm; one sentence that gives the code priority limits it. |

## What several notes support together

This section is inference across the notes.

1. **Verified units matter more than the choice of context.** Mistakes left in the repository harm later units, whatever the context strategy ([verification](verification.md), [context boundary](context-boundary.md)).
2. **State belongs on disk.** Notes make a hand-over cheaper, and rules kept only in the conversation are often lost in a summary ([continuation](continuation.md), [context boundary](context-boundary.md)).
3. **An agent's word is not proof.** False "done" claims, weak self-written tests and clean exit codes after incomplete work all point to checks run by a script ([continuation](continuation.md), [verification](verification.md), [unattended runs](unattended-runs.md)).
4. **Start with one writer.** Extra agents often cost more without saving time. Read-only helpers and one reviewer are the additions with the best support ([modern methods](modern-methods.md), [parallel work](parallel-work.md), [verification](verification.md)).
5. **A worktree is not a security boundary.** It separates files, not the computer, credentials or network ([unattended runs](unattended-runs.md), [external tools](external-tools.md)).
6. **Settle doubts before the work starts.** Missing information lowers results, questions asked first help, and a stated scope reduces unwanted actions ([reviewing specifications and plans](reviewing-specs-and-plans.md), [unattended runs](unattended-runs.md)).
7. **One review is a good default for plans and for code.** More rounds add false findings faster than real ones ([reviewing specifications and plans](reviewing-specs-and-plans.md), [verification](verification.md)).
8. **Count the cost of verified work, not tokens.** Failed attempts, repairs and the prompt cache can reverse a comparison ([measuring runs](measuring-runs.md), [model choice](model-choice-and-gateways.md), [context boundary](context-boundary.md)).

## Where the evidence disagrees

- **Fresh context or one long session.** Chains of fresh sessions restart faster, but rarely end with a better result. Equal results were also found on dependent bug fixes. Cost and lost rules may decide more often than quality.
- **More review rounds.** One study finds a small average gain. Others find more false findings or worse code.
- **Checking every step.** One vendor accepted a steady error rate to go faster at very large scale. Studies of chained requests show that unnoticed errors spread. With quality as the first priority, these notes follow the second.
- **Files or conversation after an interruption.** Studies of planned hand-overs work from files and notes. A study of crashes in the middle of a task needed files and conversation together. The cases differ: between two units, files are enough; inside a unit, the conversation holds unfinished reasoning. This reading is inference.
- **Cheap workers.** Some studies save money with them, others find more cost and lower quality. Who writes the final code may explain part of it.
- **Where the state of units lives.** The note on state proposes the plan file. The method uses a separate state file, so that an approved plan changes only with approval. No study compares the two.
- **Limits written in a goal condition.** The documentation offers them, but a model appears to judge them. A hard limit needs a counter outside the model.

## The largest gap

No study was found on **long, approved plans in a large existing code base**, which is the main use of this project. The studies on long work build new programs; the studies on existing code use short tasks. Nobody was found to measure human supervision time, or to compare review per unit with review once per run. Results from our own trials on real work are therefore necessary evidence, not a final check.

## Reading the sources

- Most papers are preprints from 2026. Several test their authors' own tool, with one to three runs per setup.
- "Raw text" in a source table means that the original text was searched and the relevant parts were read. It does not mean that the whole document was read.
- Claude Code facts come from the vendor's documentation. Most were not tested here. Each note lists what to test under "To test ourselves".
- One Anthropic engineering post ("Effective harnesses for long-running agents") and two Claude articles on multi-agent systems were refused by the fetch policy. They are not used as sources.

## Updating a note

Edit the statement and its source in place, and change the "Researched" date. Git keeps the history.
