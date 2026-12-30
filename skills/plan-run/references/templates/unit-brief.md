# Unit <id>: <name>

You build this one unit. You do not see the earlier conversation: everything you need is here or in the files named here.

- **Goal:** <the behaviour that must exist at the end>
- **Read first:** <plan section, specification section, files>
- **Start from:** commit <hash>, in <folder or worktree>
- **May change:** <files>
- **Must not change:** <files, interfaces, existing tests>
- **Interfaces to respect:** <signatures, formats, or their file>
- **Project rules that matter here:** <rules>
- **Known problems and earlier attempts:** <facts, or none>

## Finished when

- [ ] `<check command>` passes.
- [ ] A test for the new behaviour failed before the change and passes now.
- [ ] The work is committed, with only the files of this unit.

## Never

- Push, merge, or change another branch.
- Use Git commands that destroy work: `reset --hard`, `clean`, `checkout` or `restore` on files that you did not change, forced actions, rewritten history.
- Start other agents.
- Change the plan or the state file.

## If something is not clear

- Local and easy to undo: decide.
- Wider, but can be undone: decide and record it in the report.
- It changes the plan, an interface or data, or cannot be undone: stop and report the question.
- The same problem fails twice: stop and report it.
- A test or the plan looks wrong: say so. Do not change the test to make it pass.

**Write the full report to `<path>` before your final message.** Then answer with its summary only, in 15 lines or fewer. If the message is lost, the file remains.
