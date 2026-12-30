# ADR-004: The login on the stream, in a folder in memory

## Status

Accepted

## Date

2026-12-29

## Context

The login of the run is a token for the model. It must reach the boundary, but not the preparation. `PREPARE` runs with an open network, and what it starts could send the token elsewhere.

The token must also stay out of the places where others can read it for a long time: the list of processes of the computer, the settings of the engine (`docker inspect` shows the environment of a container), and any file that is still there after the run.

In version 1.0.0 the launcher passes the login with `-e NAME`, and the engine takes the value from its environment. The value is on no command line. But it is in the environment of the whole boundary, so `PREPARE` must remove it by hand. And each family of engines has its own form of this.

## Decision

The login is the first part of the stream of [ADR-003](ADR-003-one-stream-for-the-input.md): one line `NAME=value` for each variable.

- Root writes the lines into `/run/login/login`. The engine mounts `/run/login` as a file system in memory (`tmpfs`), with mode 700, `noexec` and `nosuid`.
- Root reads the file when the run starts, deletes it at once, and gives the values only to the environment of the run.
- If `/run/login` is not in memory, the boundary does not start.
- The login is never an environment variable that the engine gets, and it is never on a command line.

## Alternatives considered

### `-e NAME`, with the value from the environment of the launcher

- For: the value is on no command line, and it is simple.
- Against: the value is in the settings of the boundary for as long as the boundary exists. It is in the environment of the whole boundary, so `PREPARE` must remove it by hand. Each family of engines has its own form.
- Rejected.

### `--env-file`

- For: the value is on no command line.
- Against: a file with the login is on the disk of the computer that starts. The value is in the settings of the boundary, as with `-e`.
- Rejected.

### Two roads: `-e NAME` for the family of Docker, the stream for the others

- For: it is the smallest change for Docker and Podman.
- Against: there are two roads to build, to test and to explain. The road of `-e NAME` keeps its openings.
- Rejected.

### Only a variable of the entry point, without a file

- For: there is no mount to ask from the engine.
- Against: the root process keeps the login in its memory during the whole preparation, and no test can see where the login rests. With a file, the boundary checks the place before it writes, and the file is gone before the run starts.
- Rejected.

## Consequences

- The login is on no command line, in no setting of the engine, and in no file of the boundary after the run starts. The tests can check the first and the last.
- `PREPARE` never has the login. It no longer removes it by hand.
- Every engine must mount the folder in memory. Docker and Podman do it with `--tmpfs`. An engine that does not do it cannot leak the login: the boundary refuses to start.
- A file system in memory can still reach the swap file of the computer when the memory is full. The memory of the run has the same limit, because every process holds its environment.
- With an engine on another computer, the login is in the memory of that computer during the run.
