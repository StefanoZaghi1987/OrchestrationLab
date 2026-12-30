# ADR-003: One stream for the input of the boundary

## Status

Accepted

## Date

2026-12-29

## Context

The launcher must give the boundary a copy of the branch. The copy is a Git bundle: it can be large, and it is binary. Together with it come the login of the run, which is a secret, and the settings of the run, which are not.

In version 1.0.0 the bundle waits in a folder of the exchange folder, and the launcher mounts that folder into the boundary as read-only. A mounted folder is created on the computer of the engine, not on the computer that runs the client ([container engines](../research/container-engines.md), finding 1). So the mount fails with an engine on another computer. It also fails from inside a development container, when the engine in it sees other folders. Each engine mounts folders in its own way, and always from the computer of the engine. The mount also puts a folder of the computer of the user inside the boundary, even if it is read-only.

## Decision

The launcher gives the engine no folder. All that the boundary needs arrives on its standard input, as one stream:

1. Zero or more lines `NAME=value`: the login of the run ([ADR-004](ADR-004-the-login-on-the-stream-in-memory.md)).
2. One empty line.
3. The Git bundle, until the end of the stream.

The engine sends the stream and closes the input after the last part. The run goes on after the end of the input. The settings of the run stay in the environment of the boundary.

## Alternatives considered

### The mounted folder of the exchange folder

- For: it is simple, and no byte goes over the connection of the engine.
- Against: it does not work with an engine on another computer, nor from inside a development container. It puts a folder of the computer of the user inside the boundary.
- Rejected.

### Three steps with a copy: `create`, `cp`, `start`

- For: no folder is mounted. `cp` goes over the connection of the engine, so an engine on another computer works.
- Against: the login cannot go by `cp` into a folder in memory, because that folder is mounted only when the boundary starts. So the login needs a second road. They are three commands where one is enough.
- Rejected.

### Five steps with a marker

- For: each file takes its own road.
- Against: five commands have more points of failure. The boundary must wait for the marker and needs a time limit. The login still needs its own road.
- Rejected.

### A byte count before the bundle

- For: the stream can stay open after the bundle.
- Against: both sides must agree on a number. In one try on Alpine, the last bytes were lost with `head -c` of BusyBox. A guess is that `head` read past the count ([what is tested](../specs/isolated-run.md#what-is-tested)). One try is no proof. But the end of the stream needs no tool and no number.
- Rejected.

## Consequences

- An engine on another computer, and an engine inside a development container, get the bundle as they get the login: over their connection.
- The boundary reads the login first, so the bundle can take all that follows without a count.
- "The run goes on after the end of the standard input" is part of the contract of an engine. Each engine must be tried on it. Docker does it, in one try. Podman was not tried.
- A stream that ends early leaves an incomplete bundle. The clone fails, and the boundary does not start.
- The launcher sends the stream part by part. It does not hold the whole bundle in its memory.
