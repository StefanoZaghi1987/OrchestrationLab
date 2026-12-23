# Rule for the instruction file

Copy the text in the block into the instruction file of your project, such as `AGENTS.md` or `CLAUDE.md`. Then every session knows when to choose a run shape and how. Replace the path. If the two repositories are next to each other, use the relative path `../OrchestrationLab`: it is the same on Windows, Linux and WSL. Keep the rule short, because the agent reads it in every session.

```markdown
## Running an approved plan

Before you carry out an approved plan with more than two units, or a new milestone of it:

1. Read `<path to OrchestrationLab>/docs/method/choosing.md` and follow it.
2. Ask your open questions in one group, before the work starts.
3. Show two or three ways to run the plan, the recommended one first, with time,
   tokens, my presence and the main risk. Write "no data" where you have no measure.
4. Wait for my choice. If I asked you to choose, choose, and write the reason.
5. Record the choice in a run brief, and create the state file. Commit the
   plan and both files on a branch for the run before the first unit starts.

Always ask me before you use several writers at the same time, work while I am away, or start
a script that opens sessions.
A unit is done only when its check has passed on a commit.

During a run, after a compaction and at the start of a session: read the run brief and the
state file again before you go on. Trust them, the code and the checks, not the summary.
```

A sentence in an instruction file is a request, not a barrier. Block dangerous actions with the permission rules of the harness.
