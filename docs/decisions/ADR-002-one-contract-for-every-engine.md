# ADR-002: One contract for every engine

## Status

Accepted

## Date

2026-12-29

## Context

The launcher, `run_isolated.py`, starts a run inside a boundary. In version 1.0.0 that boundary is a Docker container. The launcher finds only `docker`, and every step of a run is a command of Docker.

The same run is wanted with other engines (Podman now; LXD and others can follow) and from other places (WSL, a remote server, a development container). Engines do not share one command line. LXD has `launch`, `exec` and `file push` ([lxd](../research/lxd.md)). Kubernetes has pods, and its baseline rules refuse the capability that the boundary needs ([container engines](../research/container-engines.md)).

## Decision

The launcher speaks to an engine only through seven operations, in the order of a run: `build`, `start`, `running`, `stop`, `take`, `remove` and `log`.

- An engine is a class with these operations and a default base image.
- Programs that share a command line form one family and one file. Today that is the family of Docker, with `docker` and `podman`.
- An engine joins with one line in the list `ENGINES`.
- The contract names no product. It is in [the specification of the isolated run](../specs/isolated-run.md#the-engine).

## Alternatives considered

### A branch for each engine inside the launcher

- For: no new file at the start.
- Against: the flow of a run (the bundle, an interruption, the collection of the commits) and the commands of each engine grow together. Every new engine changes the launcher and its tests. The launcher cannot be tested without the engines.
- Rejected for these reasons.

### One launcher for each engine

- For: each launcher stays small.
- Against: the flow of a run is the same for every engine. A correction must be made in each launcher.
- Rejected.

### The command line of a tool as the contract

- For: nothing to build for the engine of that tool.
- Against: the tool decides what the boundary is. A Workshop mounts the project folder in write mode and leaves the network open, so it is no boundary for an unattended run ([Workshop](../research/ubuntu-workshop.md)).
- Rejected.

### One file for each engine

- For: each engine has a file of its own.
- Against: `docker` and `podman` share every command. Two files would hold the same code twice, and a correction would be made twice.
- Rejected.

## Consequences

- A new engine is one line, and a program with another command line is also a new file. The launcher and its tests do not change.
- The launcher can be tested with a replaced engine, on a computer without any engine.
- An engine that cannot do one operation cannot join without a change of the contract, and that change is a new decision. The research found no way to copy `/out` from a pod that ended. That is an inference from the model, not a quote ([container engines](../research/container-engines.md)).
- Two engines with one command line share a file, so a correction is made once.
- A page calls an engine "tested" only after the test with a real engine passes on it.
