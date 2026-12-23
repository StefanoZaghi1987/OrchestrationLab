# What breaks when one project is used from Windows and from WSL on the same computer?

Researched: 2026-12-22

## Short answer

Files and commits cross the border well. Absolute paths, worktrees and everything in the home folder do not. Microsoft advises against working on the same files from both systems, so one clone for each system is the clean solution. Confidence is high for the tested facts, which were seen on one computer only, and moderate for the general advice.

## Findings

### 1. The vendor advises to keep files on the system that uses them (strong, documented)

"We recommend against working across operating systems with your files, unless you have a specific reason for doing so." For the best speed, files for Linux tools belong in the Linux file system, and files for Windows tools in the Windows one [S1]. No number is given, and we did not measure the speed.

### 2. One clone can be read from both sides (tested)

A clone on the Windows disk, with `* text=auto eol=lf` in `.gitattributes`, showed a clean `git status` on both systems. The scripts and tests of this repository passed on both [T1].

### 3. A worktree works only on the system that made it (tested)

- A worktree made on Windows holds a line such as `gitdir: C:/…`. Git in WSL answered "fatal: not a git repository" inside it [T2].
- From WSL, `git worktree prune -n -v` listed this healthy worktree for removal: "gitdir file points to non-existent location" [T2]. This was a dry run. Without `-n`, the record would be deleted.

### 4. Relative worktree paths help only if every Git is recent (documented and tested)

Git can link worktrees with relative paths, through `--relative-paths` or `worktree.useRelativePaths`. The documentation warns that this is "incompatible with older versions of Git" [S2].

The test confirmed it. A repository with one relative worktree, made with Git 2.56, worked in WSL with Git 2.53. Git 2.34, the version in an Ubuntu 22.04 installation, refused the main repository too: "unknown repository extension found: relativeworktrees" [T3].

### 5. Each system has its own harness state (tested)

Claude Code on Windows and in WSL used two home folders, with separate settings, skills and transcripts. The versions were different too: 2.1.355 and 2.1.311 [T1]. So a session of one system is not in the list of the other (inference), and a measure that reads one folder misses half of the work.

### 6. Commands differ (documented and tested)

- On Windows, Claude Code runs hooks and the status line in Git Bash, or in PowerShell if Git Bash is missing. Backslashes in the command are lost in Git Bash, so paths need forward slashes [S3].
- One of two Ubuntu installations had `python3` but no `python` [T1].

## What this means for choosing a run shape

All points are inference.

- The run shape does not change. `session-chain` crosses the border most easily, because each session starts from files.
- `coordinated-workers` stays on one system: its workers live in the session.
- Parallel writers with worktrees stay on one system.
- Skills and rules that a project needs belong in the project, not in a home folder.

## Disagreements and limits

- All tests ran on one computer: Windows 11 with Git 2.56.1, Ubuntu 22.04 with Git 2.34.1, and Ubuntu 26.04 with Git 2.53.0, on 2026-12-22.
- Only repositories on the Windows disk were tested. The opposite case, Windows tools on files inside WSL, was not.
- A Linux computer without Windows, and macOS, were not tested on a real machine. CI covers Ubuntu.

## To test ourselves

1. How much slower are the tests of a real project on the disk of the other system?
2. Does a run started on Windows continue in WSL from the files, without a lost decision?

## Sources

| ID | Source and link | Date or version | How read | Type |
|---|---|---|---|---|
| S1 | [Working across Windows and Linux file systems](https://learn.microsoft.com/en-us/windows/wsl/filesystems) | Read 2026-12-22 | Raw text, relevant section | Official documentation |
| S2 | [git-worktree](https://git-scm.com/docs/git-worktree) and [git-config](https://git-scm.com/docs/git-config) | Read 2026-12-22 | Raw text, relevant sections | Official documentation |
| S3 | [Claude Code: status line](https://code.claude.com/docs/en/statusline) and [hooks](https://code.claude.com/docs/en/hooks) | Read 2026-12-22 | Raw text, searched | Official documentation |

Our own tests:

| Test | What was done |
|---|---|
| T1 | The checks and tests of this repository from Windows and from Ubuntu 22.04 on the same clone; versions and folders of both installations compared |
| T2 | New repository and worktree made on Windows, then `git status`, `git worktree list` and `git worktree prune -n -v` from WSL |
| T3 | The same with `git worktree add --relative-paths`, opened with Git 2.34.1 and 2.53.0 |

## Not verified

- Claude Code sessions that cross the border by a shared `CLAUDE_CONFIG_DIR`: not tried. Two versions that write one folder could damage it (inference).
- Reports on the speed of shared drives were not searched.
