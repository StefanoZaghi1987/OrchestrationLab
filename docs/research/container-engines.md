# Which container engines can run the boundary of `run_isolated.py`, and what differs between them?

Researched: 2026-12-29

The **Boundary** of an unattended run is the container that [the launcher](../../tools/run_isolated.py) builds. The [Dockerfile](../../tools/container/Dockerfile) and the [entrypoint](../../tools/container/entrypoint.sh) fix what an engine must provide. The container starts as root with all capabilities dropped and six added back (NET_ADMIN, SETUID, SETGID, SETPCAP, DAC_OVERRIDE, KILL), with `no-new-privileges`, a pids limit, and an init process that reaps zombies and forwards signals. Root closes the network with iptables inside the container's own network namespace, then starts the agent as the unprivileged user with `setpriv`. `/out` is a folder only root can read, and the launcher copies it out after the run, also from a stopped container. The exit status of the entrypoint must reach the launcher.

The work gives every engine the same operations: build the image of the boundary, start it in the foreground with the input of the run on its standard input, tell whether it runs, stop it and keep its files, copy `/out` out also from a stopped boundary, remove it, and show its log. The operations are one contract for every engine; [the specification](../specs/isolated-run.md#the-engine) lists them. A stop that keeps the files lets an interrupted run be collected.

## Short answer

Docker and Podman document the flags of the boundary and the same exit-code convention (125, 126, 127, otherwise the contained command's code), and both document `cp` from a stopped container. nerdctl documents the same flags, with two gaps for this use: `cp` is described only for a running container, and `logs` only for containers started detached; it also documents no remote client. Remote use is documented for Docker (`DOCKER_HOST=ssh://`, `tcp://`, `docker context`) and Podman (`--remote`, `podman system connection`).

Rootless variants of all three document the same flags, but no page states that iptables works inside the container's own network namespace there. Rootless Docker limits `--cap-add` to the container's user namespace, and Podman warns that a container in a user namespace has no more privileges than its user; both make the NET_ADMIN step unproven rather than documented. Kubernetes is ruled out by its own Pod Security Standards: the Baseline profile allows only a fixed capability list, and NET_ADMIN is not on it. Nesting is documented with conditions: Docker-in-Docker needs `--privileged`, Podman in Podman needs `--privileged` or a fixed set of extra rights.

## Findings

### 1. Docker with root: everything the Boundary needs is documented (strong, documented)

The flags map one to one to the needs: `--cap-drop` and `--cap-add` (the manual's own example adds NET_ADMIN to change the network inside the container) [S1]; `--security-opt no-new-privileges`, "Disable container processes from gaining new privileges" [S2]; `--pids-limit` [S2]; `--tmpfs` [S2]; and `--init`, "Run an init inside the container that forwards signals and reaps processes" [S2]. `-e NAME` without a value propagates the variable's value from the host environment [S1].

The exit codes are documented [S1]: 125 when the error is with the Docker daemon itself, 126 when the contained command cannot be invoked, 127 when it cannot be found, and any other code is the exit code of the contained command.

Docker also documents these commands: `exec -i` keeps standard input open [S3]; `logs --follow` keeps streaming new output [S5]; `wait` blocks until containers stop and prints their exit codes [S6]; `cp` works with "a running or stopped container" and can stream a tar archive through standard input or standard output [S4]; `rm` removes one or more containers [S2]. `build` sends the build context to the builder, which shows "transferring context" for a local directory [S13].

Remote use is documented in three places: a `docker context` holds an endpoint and can be created with `host=ssh://` or `host=tcp://`, selected with `docker context use`, `DOCKER_CONTEXT` or `--context` [S7]; `DOCKER_HOST=ssh://user@host` connects to a remote engine over SSH, with advice to reuse one SSH connection [S8]; a daemon can also listen on `tcp://`, where the docs say remote access without TLS is not recommended [S9]. That these commands behave the same against a remote engine is inference: they are client commands that stream to the daemon (the build context is transferred [S13], `cp` streams tar [S4]), but no page describes them per remote transport.

One documented fact concerns bind mounts: "Bind mounts are created to the Docker daemon host, not the client. If you're using a remote Docker daemon, you can't create a bind mount to access files on the client machine in a container" [S12].

### 2. Docker without root: the same flags, capabilities narrowed to the user namespace (strong for the limits; the iptables step is not verified)

Rootless mode "executes the Docker daemon and containers inside a user namespace" and uses no setuid binaries except `newuidmap` and `newgidmap` [S10]. Networking goes through RootlessKit: the container's IP address is namespaced inside RootlessKit's network namespace, and network and port drivers (user-mode stacks) carry the traffic; `--net=host` was namespaced inside RootlessKit until Engine v29.5 [S11].

The documented limits that touch the Boundary: AppArmor, checkpoint, overlay networks and SCTP are not supported; cgroups work only with cgroup v2 and systemd; and — the important one — "Capabilities added with `--cap-add` apply only to resources governed by the container's user namespace. They don't grant privileges over host or other global resources. As a result, operations that require capabilities in the initial user namespace can still fail" [S11]. NET_ADMIN is scoped to network namespaces, not to the initial user namespace, and a rootless container keeps its own network namespace; that iptables then works inside it follows from neither statement. No Docker page settles it: not verified.

### 3. Podman: the same flags and the same exit codes, with root and without (strong, documented)

The flags exist with the same meaning: `--cap-add` and `--cap-drop`, with a warning that capabilities outside a user namespace are dangerous and a reference to `user_namespaces(7)` [S16]; `--security-opt no-new-privileges`, described with the `execve(2)` mechanics like Docker's [S16]; `--pids-limit`, default 2048 where the pids controller exists [S16]; `--tmpfs`, with default options `rw,noexec,nosuid,nodev` [S16]; `--init`, "Run an init inside the container that forwards signals and reaps processes", with one extra sentence: "For remote clients, the server's containers.conf determines the default" [S16]. `-e NAME` takes the value from the host environment when the variable is set there [S16].

The exit status is documented with the same numbers: "the exit codes follow the **chroot**(1) standard" — 125 the error is with Podman itself, 126 the contained command cannot be invoked, 127 it cannot be found, otherwise the contained command's exit code [S15]. The commands exist too: `exec -i` makes standard input available to the contained process [S19]; `cp` works when the containers are "either running or stopped" and streams tar through `-` [S18]; `logs --follow` follows the log output [S19]; `wait` waits for a container to stop and prints its exit code, and one flag, `--latest`, is documented as not available with the remote client [S19].

Remote use is a first-class mode: the global `--remote` flag, or `--connection`, or `CONTAINER_HOST`, whose `ssh` schema is the default and reaches a Unix socket on the remote host over SSH; `tcp` is documented as "an unencrypted, unauthenticated TCP connection" [S20]. `podman system connection add` records destinations of the forms `ssh://`, `unix://` and `tcp://`, with a default mark, port and identity file [S21]. Documented remote caveats: several `build` options are unavailable remotely, and an output archive is written on the remote host [S22]; `build` uses code from the Buildah project [S22].

Rootless Podman uses pasta by default: "private ... uses the **bridge** mode for rootful containers and **pasta** for rootless ones", and pasta is "the default for rootless containers and only supported in rootless mode" [S16]. Pasta is a user-mode networking tool and the rootless tutorial says one must be installed for unprivileged network namespaces [S30]. The default rootful network is a bridge called `podman` on 10.88.0.0/16 [S16]. The rootless shortcomings page lists what the Boundary should expect: no binding of ports below 1024, no resource limits on cgroups v1, required `subuid`/`subgid` entries, no native overlayfs before kernel 5.12, and device nodes that fail even in privileged containers [S17]. The `--privileged` page states the general rule: "Containers running in a user namespace ... cannot have more privileges than the user that launched them" [S23]. Whether `--cap-add NET_ADMIN` then allows iptables inside the container's own pasta namespace is not documented: not verified.

### 4. nerdctl with containerd: the same commands, two documented gaps (strong, documented)

The flags all exist: `--init` (same wording as Docker, plus `--init-binary`), `--pids-limit`, `--security-opt no-new-privileges`, `--cap-add` and `--cap-drop`, `--tmpfs`, `-e`/`--env` [S25]. The commands exist: `exec -i` keeps standard input open; `wait` blocks until containers stop and prints their exit codes; `logs -f` follows the output, but "only containers created with `nerdctl run -d` are supported"; `cp` streams tar through `-`, but its description is "Copy files/folders between a **running** container and the local filesystem", and it carries a warning that it is designed only for trusted, cooperating containers; `build` "needs buildkitd to be running" [S25]. Rootless mode uses `containerd-rootless-setuptool.sh`, and its docs state that resource-limit flags require systemd and cgroup v2, and that the RootlessKit network driver is slirp4netns by default, with vpnkit, pasta, gvisor-tap-vsock and an experimental lxc-user-nic as alternatives [S26]; the README lists rootless as an optional feature [S27]. No remote client is documented: neither the command reference nor the README describes an equivalent of `DOCKER_HOST=ssh://` or `--remote` [S25][S27].

### 5. LXD: a system container manager (documented)

LXD runs full systems with their own init system rather than single applications, so an engine on top of it is a different question from the flag mapping above. Its instance option `security.nesting` says "Whether to support running LXD (nested) inside the instance" [S29], which is the switch that nested containers need. The engine work for LXD is a separate note: see lxd.md.

### 6. Kubernetes: the Baseline profile refuses the container (strong, documented)

The Pod Security Standards fix what a Pod may add. The Baseline profile restricts `capabilities.add` to a fixed list: AUDIT_WRITE, CHOWN, DAC_OVERRIDE, FOWNER, FSETID, KILL, MKNOD, NET_BIND_SERVICE, SETFCAP, SETGID, SETPCAP, SETUID, SYS_CHROOT. NET_ADMIN is not on the list, so a cluster that enforces Baseline refuses the Boundary; five of the six capabilities the entrypoint needs would pass, NET_ADMIN would not [S28]. The Restricted profile is stricter: containers must drop ALL and may add back only NET_BIND_SERVICE [S28]. Baseline also forbids hostPath volumes [S28], the closest thing to a bind mount of a folder of the user's computer.

Three things have no direct equivalent (inference from the model): a folder of the computer of the client (a hostPath binds a path of the node that runs the Pod, not of the client); the exit status of a process (no client command returns it directly; it is recorded in the Pod's status); and reading files of a finished container (copying files runs a command in the container, so it needs a running one).

### 7. Inside a container: nesting is documented, with conditions (strong, documented)

Docker-in-Docker is shipped: the official image publishes `dind` and `dind-rootless` variants, and its documentation starts the inner daemon with `docker run --privileged ... docker:dind` — the outer container must be privileged. The same page warns that the generated TLS certificates matter when the daemon socket is reachable over a shared network namespace [S14]. The `dind-rootless` variant runs the inner daemon as a non-root user [S14].

The Podman team's post "How to use Podman inside of a container" opens with "Container engines require privileges ... you need a fair amount of privilege" [S24]. The easiest way is `--privileged`, for rootful-in-rootful and for rootless-in-rootful, where the inner Podman "uses the user namespace to create a confined container within the privileged container" [S24]. Without `--privileged`, rootful-in-rootful needs SYS_ADMIN and MKNOD, `/dev/fuse` for fuse-overlayfs storage, and SELinux separation disabled; inside an outer Docker the same recipe also relaxes seccomp, "since Docker has a slightly stricter seccomp policy than Podman" [S24]. Rootless-in-rootless is treated in a second part of the series [S24]. Podman inside LXD needs the nesting switch above [S29]; the detailed conditions are covered in the LXD note: see lxd.md.

### 8. Evidence against "this engine can run the Boundary"

- **nerdctl:** `cp` is documented only between a running container and the local filesystem, while the collect step copies `/out` from a stopped container; `logs` works only for containers started detached [S25].
- **Rootless Docker:** `--cap-add` applies only within the container's user namespace; AppArmor and cgroup v1 support are missing [S11].
- **Rootless Podman:** no resource limits on cgroups v1, and a container in a user namespace cannot have more privileges than its user [S17][S23].
- **Kubernetes:** the Baseline capability list excludes NET_ADMIN, and Restricted allows only NET_BIND_SERVICE [S28].
- **Podman remote:** the server's `containers.conf` decides whether `--init` is on by default, so a launcher that omits the flag could run without the reaper [S16].

## What this means for the design

All of this section is inference from the findings.

**One command set covers Docker and Podman.** Docker and Podman document the same security flags [S2][S16] and the same exit-code convention [S1][S15], so one engine class can serve both programs, and it can return 2 for the codes 125, 126 and 127, which both document as an error of the engine itself. The differences to absorb are small: Podman's pids default (2048 [S16]) differs from Docker's (not documented [S2]), so the engine passes the limit explicitly; the stop timeout flag exists in both. nerdctl documents the same flags [S25], but it is not an engine of this work: its `cp` is described only for a running container, while an engine must copy `/out` out also from a stopped boundary, and its `logs` works only for containers started detached [S25].

**The input arrives as one stream on the standard input of the boundary.** The bind mount is documented to resolve on the daemon host [S12], so it cannot address a folder of the client over `ssh://`. The design gives the engine no folder: the login, an empty line and the Git bundle arrive as one stream on the standard input of the boundary ([ADR-003](../decisions/ADR-003-one-stream-for-the-input.md)). The clients already move byte streams to the server — `cp` streams a tar archive [S4][S18] and `build` transfers the context [S13][S22] — and finding 1 reads the client commands as streams to the daemon, so the stream of the input follows the same road (inference).

**Few details of an engine reach the boundary.** The boundary refuses DNS on port 53, TCP and UDP, on every address ([the specification](../specs/isolated-run.md#what-holds-during-a-run)), so the entrypoint holds no address of an engine; the network of Podman, a different bridge rootful [S16] and pasta rootless [S16][S30], changes nothing in it. Copy-out after a stop is documented for Docker and Podman [S4][S18] but not for nerdctl [S25], and the design keeps the boundary until it is collected. For Podman remote, the engine passes `--init` explicitly rather than trusting the server default [S16].

**Rootless engines are a separate support level.** The flags exist everywhere, but the decisive step — iptables inside the container's own network namespace — is documented nowhere for any rootless engine, and the two engines' own pages put explicit limits on `--cap-add` [S11] and on privileges in a user namespace [S23]. Also, resource limits need cgroup v2 with systemd for rootless Docker [S11] and rootless nerdctl [S26], and Podman documents no limits at all on cgroups v1 [S17]. Promise rootless support only after the tests below.

**Kubernetes is not an engine for this launcher.** The capability list alone rules out Baseline and Restricted clusters [S28], and the four missing equivalents would force a redesign of every operation. Keeping it as separate work matches the evidence.

## Disagreements and limits

- The Docker run reference was read both as the CLI's own page [S1] and as the generated docs page [S2]; the other Docker pages were read from the documentation repository's `main` branch, and the Podman, nerdctl and Kubernetes pages likewise. Released versions can differ in wording and defaults.
- Docker documents 125 as "the error is with Docker daemon itself" [S1]; Podman documents 125 as "The error is with Podman itself" [S15]. The numbers agree; the wording differs, and neither documents which single failure produced the code.
- The nerdctl `cp` wording ("running container" [S25]) may describe intent rather than a hard limit; no page states that a copy from a stopped container fails. Nothing settles it.
- The absence of a statement that iptables works inside a rootless container is not evidence that it fails. No source was found on either side, for any of the three rootless modes.
- Nothing was run. Every finding here comes from documentation and source text, not from execution.

## To test ourselves

1. Rootless Docker and rootless Podman (pasta): start a container with the Boundary's flags and run the entrypoint; does the iptables block succeed, and does the closed-network self-check pass?
2. nerdctl: does `cp` copy `/out` out of a stopped container, and does `wait` print the entrypoint's exit code?
3. Run a whole isolated run against `DOCKER_HOST=ssh://` and against `podman --remote`, and compare the exit status and the collected result with a local run.
4. Podman remote: check whether `--init` must be passed explicitly because the server's `containers.conf` sets the default.
5. Podman: does a run go on after the end of the standard input of `podman run -i`?
6. `--pids-limit`: inspect the container on each rootless engine with cgroup v2 and confirm the limit is applied.
7. Kubernetes: create a Pod that adds NET_ADMIN in a cluster enforcing Baseline, and record the admission refusal.

## Sources

All pages were read on 2026-12-29. "Raw text" means a downloaded file, searched and read in the relevant parts, not a model summary. Docker CLI reference pages marked "docs.docker.com" are the generated pages served by the documentation site; pages marked "docs source" are the Markdown sources of the same documentation.

| ID | Source and link | Date or version | How read | Type |
| --- | --- | --- | --- | --- |
| S1 | Docker CLI source: [run.md](https://raw.githubusercontent.com/docker/cli/master/docs/reference/run.md) | `master` | Raw text | Source documentation |
| S2 | [docker container run reference](https://docs.docker.com/reference/cli/docker/container/run/), [rm reference](https://docs.docker.com/reference/cli/docker/container/rm/) | Site of 2026-12-29 | Raw text (HTML stripped) | Official docs |
| S3 | [docker container exec reference](https://docs.docker.com/reference/cli/docker/container/exec/) | Site of 2026-12-29 | Raw text (HTML stripped) | Official docs |
| S4 | [docker container cp reference](https://docs.docker.com/reference/cli/docker/container/cp/) | Site of 2026-12-29 | Raw text (HTML stripped) | Official docs |
| S5 | [docker container logs reference](https://docs.docker.com/reference/cli/docker/container/logs/) | Site of 2026-12-29 | Raw text (HTML stripped) | Official docs |
| S6 | [docker container wait reference](https://docs.docker.com/reference/cli/docker/container/wait/) | Site of 2026-12-29 | Raw text (HTML stripped) | Official docs |
| S7 | Docker docs source: [contexts.md](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/manage-resources/contexts.md) | `main` | Raw text | Official docs source |
| S8 | Docker docs source: [protect-access.md](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/security/protect-access.md) | `main` | Raw text | Official docs source |
| S9 | Docker docs source: [remote-access.md](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/daemon/remote-access.md) | `main` | Raw text | Official docs source |
| S10 | Docker docs source: [rootless mode](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/security/rootless/_index.md) | `main` | Raw text | Official docs source |
| S11 | Docker docs source: [rootless troubleshooting](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/security/rootless/troubleshoot.md) | `main` | Raw text | Official docs source |
| S12 | Docker docs source: [bind-mounts.md](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/storage/bind-mounts.md) | `main` | Raw text | Official docs source |
| S13 | Docker docs source: [build context](https://raw.githubusercontent.com/docker/docs/main/content/manuals/build/concepts/context.md) | `main` | Raw text | Official docs source |
| S14 | Official Docker image documentation: [docker README](https://raw.githubusercontent.com/docker-library/docs/master/docker/README.md) | `master` | Raw text | Official image docs |
| S15 | Podman source: [podman-run.1.md.in](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-run.1.md.in) | `main` | Raw text | Source documentation |
| S16 | Podman source: option pages [init](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/init.md), [cap-add](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/cap-add.md), [pids-limit](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/pids-limit.md), [tmpfs](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/tmpfs.md), [security-opt](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/security-opt.md), [env](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/env.md), [network](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/network.md), and [podman-network.1.md](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-network.1.md) | `main` | Raw text | Source documentation |
| S17 | Podman source: [rootless.md](https://raw.githubusercontent.com/containers/podman/main/rootless.md) (podman-rootless(7)) | `main` | Raw text | Source documentation |
| S18 | Podman source: [podman-cp.1.md](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-cp.1.md) | `main` | Raw text | Source documentation |
| S19 | Podman source: [podman-exec.1.md.in](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-exec.1.md.in), [podman-logs.1.md.in](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-logs.1.md.in), [follow option](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/follow.md), [interactive option](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/interactive.md), [podman-wait.1.md.in](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-wait.1.md.in) | `main` | Raw text | Source documentation |
| S20 | Podman source: [podman.1.md](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman.1.md) | `main` | Raw text | Source documentation |
| S21 | Podman source: [podman-system-connection-add.1.md](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-system-connection-add.1.md), [podman-system-connection.1.md](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-system-connection.1.md) | `main` | Raw text | Source documentation |
| S22 | Podman source: [podman-build.1.md.in](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/podman-build.1.md.in) | `main` | Raw text | Source documentation |
| S23 | Podman source: [privileged option](https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/privileged.md) | `main` | Raw text | Source documentation |
| S24 | Podman blog: [How to use Podman inside of a container](https://podman.io/blogs/2021/07/02/podman-inside-container) (read through [the Red Hat copy](https://www.redhat.com/en/blog/podman-inside-container), which served the full text) | 2021-07-02, Podman 3.2 | Raw text (HTML stripped) | First-party post |
| S25 | nerdctl source: [command-reference.md](https://raw.githubusercontent.com/containerd/nerdctl/main/docs/command-reference.md) | `main` | Raw text | Source documentation |
| S26 | nerdctl source: [rootless.md](https://raw.githubusercontent.com/containerd/nerdctl/main/docs/rootless.md) | `main` | Raw text | Source documentation |
| S27 | nerdctl source: [README.md](https://raw.githubusercontent.com/containerd/nerdctl/main/README.md) | `main` | Raw text | Source documentation |
| S28 | Kubernetes docs source: [pod-security-standards.md](https://raw.githubusercontent.com/kubernetes/website/main/content/en/docs/concepts/security/pod-security-standards.md) | `main`, site at v1.38 | Raw text | Official docs source |
| S29 | [LXD instance options reference](https://documentation.ubuntu.com/lxd/en/latest/reference/instance_options/) | Site of 2026-12-29 | Raw text (HTML stripped) | Official docs |
| S30 | Podman source: [rootless_tutorial.md](https://raw.githubusercontent.com/containers/podman/main/docs/tutorials/rootless_tutorial.md) | `main` | Raw text | Source documentation |

## Not verified

- Whether iptables works inside the container's own network namespace under rootless Docker, rootless Podman (pasta) and rootless nerdctl: no primary statement was found in any of the three documentations.
- nerdctl `cp` with a stopped container: the documentation describes only a running container; the behaviour was not tested.
- Podman `cp` with the remote client: the manual lists no exception, but remote behaviour was not verified.
- The kubectl `cp` reference page: opened, but only the site navigation could be extracted; the statement about reading files of a finished container in the Kubernetes section is inference from the mechanism, not a quote.
- The pasta documentation (passt.top) about networking inside the container namespace was found but not read; it may settle the rootless iptables question.
- Released-version man pages of Podman and nerdctl were not consulted; the sources are the `main` branches of their repositories.
