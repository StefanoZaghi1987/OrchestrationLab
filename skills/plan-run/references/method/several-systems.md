# Several systems on one computer

Many developers use two systems on one computer, for example Windows and Linux through WSL, with a harness on each. The method works on both, because its state is in files and Git. A few things do not cross the border, and this page says how to handle them.

## The rule

**One clone for each system. The work crosses the border as commits.**

```mermaid
flowchart LR
    subgraph W["Windows"]
        CW["Clone on the<br/>Windows disk"] --- HW["Harness, settings,<br/>transcripts"]
    end
    subgraph L["Linux or WSL"]
        CL["Clone on the<br/>Linux disk"] --- HL["Harness, settings,<br/>transcripts"]
    end
    CW <-->|"push and pull,<br/>or fetch from the other clone"| CL
```

This is the same idea as a [hand-over](context.md#a-good-hand-over) between two sessions: files and commits pass, the conversation does not. It also avoids slow access to the disk of the other system, and tools that were installed for one system only, such as `node_modules` or `.venv`.

## Pass a run from one system to the other

1. End at a verified unit. Commit the work and the state file.
2. Push the branch, or fetch it directly from the other clone.
3. On the other system, start a new session. It reads the plan, the run brief, the state file and the commits.
4. Run the check of the last unit **on this system** before you build. A unit verified on Windows is not yet verified on Linux.
5. Do not continue on the first system until the work comes back. A run has one writer.

If the product must work on both systems, name both checks in the run brief.

## What does not cross the border

| Thing | Why | What to do |
|---|---|---|
| Conversation | Each system has its own home folder, so the other harness does not find it | Continue from the files |
| Personal settings and skills | The same reason | Keep what the project needs **in the project**: instruction file, skills, shared settings |
| Absolute paths | `C:\work\app` and `/mnt/c/work/app` are one folder with two names | Write relative paths with `/` in plans, briefs, state files and instruction files |
| Worktrees | Git stores an absolute path in them | Create, use and remove a worktree on the same system |
| Transcripts for measures | One folder for each system | Give both folders to the measuring tool |
| Version of the harness | Each installation is updated alone | Compare the versions, and write the version in the run brief |
| Command names | `python` or `python3`, Bash or PowerShell | Use commands that exist on both, or name one for each system |
| Line endings | Tools of the two systems can write different ones | Fix them in the project with `.gitattributes`: `* text=auto eol=lf` |

## If both systems must use the same folder

Sometimes there is only one folder, for example because a build tool needs it. It can work, with four limits:

- only one system writes at a time;
- no worktrees, and no `git worktree prune` from the other system: it can remove the record of a worktree that is still in use;
- dependencies are installed for one system only;
- expect slower file access from the other side.

**Relative paths in worktrees** are not a general solution. Recent versions of Git offer them, but then an older Git refuses the **whole** repository, not only the worktree. Use them only if every Git that touches the repository is recent.

## A system is not a boundary

WSL looks like a separate computer, but by default it can reach the Windows drives and start Windows programs. It does not replace the boundary of an [unattended run](unattended-runs.md).

## Evidence

[Windows and WSL](https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/docs/research/windows-and-wsl.md): documentation, and tests made for this project on one computer. The steps to pass a run are a judgement that follows from [state and recovery](state-and-recovery.md).
