# What is Ubuntu Workshop, and can it be the boundary of an unattended run?

Researched: 2026-12-29

A **Boundary** is what keeps a run away from the rest of the computer, credentials and network. [The launcher](../../tools/run_isolated.py) builds its Boundary from a plain container: the project arrives as a Git bundle, the network is closed with iptables, and the agent runs as a user without rights ([the entrypoint](../../tools/container/entrypoint.sh)). Ubuntu Workshop is a product that offers "agent-ready, sandboxed development environments". This note asks whether a workshop can play a part in an unattended run, in one of two ways: (A) start the launcher from inside a workshop, with Podman or Docker nested in it; (B) an engine on LXD, the technology under Workshop, directly. Way B is later work: [the specification](../specs/isolated-run.md#what-is-not-covered) keeps the engine `lxd` out of this work.

## Short answer

Workshop is Canonical's tool for development environments defined in YAML. Each workshop is an unprivileged LXD system container (or a virtual machine) on a Linux host, created from Ubuntu cloud images, with the project directory mounted read-write and outbound network open. For an unattended run it is not a Boundary in our sense, and its own security policy says so: everything inside runs as one user with passwordless `sudo`, the project including `.git` is writable, and "Workshop doesn't filter outgoing traffic". The docs advise a separate clone of the repository for an agent that works unattended — which is what our launcher already does with its Git bundle.

The two planned ways stand on different ground. Way B (drive LXD directly) needs no Workshop at all and avoids Workshop's limits, at the cost of building what Workshop builds. Way A (nested Docker or Podman in a container workshop) is documented nowhere: nesting is enabled in the source, but no page explains nested application containers, the storage under the nested engine would be ZFS or Btrfs with constrained or slow driver choices, and Docker on the same host already breaks the workshop bridge in a way the project tests and warns about. The virtual machine runtime is the docs' own answer for running containers inside a workshop, but the project mount and the network stay open there too.

## Findings

### 1. What Workshop is (strong, documented)

The product page promises "agent-ready, sandboxed development environments with a single command", defined through YAML files and shareable between machines; it names "LXD 6.8+ is a prerequisite" and `sudo snap install --classic workshop` [S1]. The tutorial says Workshop runs on Ubuntu "and other snap-enabled Linux distributions", is compatible with WSL2, "where it uses Btrfs instead of ZFS for storage", and "relies on LXD 6.10+" [S4].

Each workshop is "an LXD system container, a full operating system environment with its own init system (**systemd**), rather than an application container that packages a single service (as with **Docker** or **Podman**)". The containers are unprivileged: "the container's root user is mapped through user namespaces to an ordinary, non-root user on the host". The `workshopd` daemon "runs in the background with elevated privileges" and talks to LXD over its local Unix socket. Workshops sit on a bridge `workshopbr0` with a `wp` DNS domain, one LXD project per user named `workshop.<USERNAME>`, and start from Ubuntu cloud images 22.04, 24.04 or 26.04. Storage is ZFS on Linux with Btrfs on WSL, and the pool must hold at least 5 GiB [S3].

The CLI runs commands inside: `workshop exec [flags] [<WORKSHOP>] [--] <COMMAND>...` waits for the command and terminates it when a timeout elapses; flags set interactive or non-interactive mode (`-i`/`-I`), environment (`--env`), working directory (`-w`) and user (`--uid 0` runs as root) [S25].

### 2. Workshop is built with coding agents in mind (strong, documented)

The docs publish `llms.txt`, a full Markdown file of all pages, and single pages by appending `.md` to a URL; Context7 serves them over MCP; a repository of three agentic skills wraps the CLI [S5]. "Coding agents are published as SDKs on the SDK Store": the page shows `sdk find agent` results with `claude-code 2.1.273`, `codex 0.156.1` and `copilot 1.0.88`, each published by Canonical with the verified-publisher mark, and `sdk info claude-code` points to `github.com/canonical/claude-code-sdk` [S5]. "An agent SDK installs the agent in the workshop, where it runs as the `workshop` user like every other command" [S5]. The Store itself is open: a publisher registers a name once, and only that publisher and its collaborators can upload under it [S6].

The same page and the multi-workshop page tell the reader to review what a workshop does not protect before letting an agent work: "an agent running with relaxed permission flags can still change anything in the project mount, reach the network, and use the interfaces connected to the workshop" [S5][S24].

### 3. Nested Docker or Podman is documented nowhere; nesting is on in the source (strong for the absence, source for the setting)

In the full text of every documentation page, "Podman" appears twice, both times only as a contrast to LXD system containers [S3][S26]. "Nesting" and "nested" appear only for YAML structures and a style-guide rule; no page documents installing or running Docker or Podman inside a workshop [S26]. No Docker or Podman SDK is documented: the product page names Ollama, OpenCode, NVIDIA CUDA, AMD ROCm, Intel OpenVino and ROS 2 [S1], and the agents page names the three agent SDKs above [S5]. Whether the Store holds a Docker or Podman SDK is not verified; the Store answers only to the `sdk` CLI, which was not run.

In the source, the container workshop always gets `security.nesting = "true"`: the setting is applied when the definition selects the container runtime, next to a comment about an LXC mount race [S7]. So the LXD-level prerequisite for nested containers holds by default, but nothing in the docs describes or supports the combination. The docs' own answer for "the workshop itself has to run LXD containers and virtual machines" is the virtual machine runtime, discussed in finding 10 [S8].

### 4. Storage decides whether way A can work (strong, documented; the application to inside a workshop is inference)

On Linux a workshop's root filesystem lives on the host's ZFS pool; on WSL2 it is Btrfs [S3][S4]. What Docker and Podman document about storage on those filesystems:

- **Docker.** The supported backing filesystems — where `/var/lib/docker/` sits — are `xfs` with ftype=1, `ext4`, `btrfs`, "(and more)" for `overlay2`; `zfs` for the `zfs` driver; `btrfs` for the `btrfs` driver [S13]. The `zfs` driver "requires one or more dedicated block devices" and "`/var/lib/docker/` must be mounted on a ZFS-formatted filesystem" [S14]. The `btrfs` driver "has known issues", "is only recommended with Docker Engine on Ubuntu or Debian systems", and wants a dedicated Btrfs block device; "in most cases you should use the `overlay2` storage driver" [S15]. ZFS is not named among `overlay2`'s supported filesystems [S13].
- **Podman.** Valid drivers are `overlay`, `vfs`, `aufs`, `btrfs` and `zfs`, and "some drivers (for example, `zfs`, `btrfs`, and `aufs`) may not work if your kernel lacks support for the filesystem". For the `overlay` driver, the `mount_program` option "is also required on systems where the underlying storage is btrfs, aufs, zfs, overlay, or ecryptfs based file systems" — the documented example is `fuse-overlayfs` [S16].

Inference: inside a container workshop, the nested engine's storage would sit on ZFS (Linux) or Btrfs (WSL). Docker there has only the `zfs` driver as a documented ZFS path, and Podman's default `overlay` would need `fuse-overlayfs`, which is slower than kernel overlayfs. On WSL the Btrfs base is a listed `overlay2` backing filesystem for Docker [S13]. No source documents either engine inside a workshop container; nothing was run.

### 5. The project mount and the network cannot be narrowed (strong, documented)

The security policy is explicit about an agent's reach inside a workshop [S2]:

- "**The project directory is writable.** Workshop mounts the entire project directory at `/project` read-write, including its `.git` directory". Git runs hooks and commands from `.git`, so files an agent writes there run on the host at the next Git use. "For an agent that works unattended, use a separate clone of the repository rather than your working copy".
- "Subdirectories and worktrees don't narrow the mount." A worktree's `.git` file points outside the mount, so Git fails inside the workshop.
- "**Everything runs as one user.** Commands, actions, and agents run as the `workshop` user, which can use `sudo` without a password, and SDK hooks run as `root`."
- "**An agent can break the workshop itself.** With `sudo`, an agent can leave the workshop unable to start... The supported way out is `workshop remove`."
- "**Outbound network access is open.** Workshop doesn't filter outgoing traffic, so an agent can reach any host that the workshop's network can reach and send project data there."

The definition file has no key that changes any of this: its top-level fields are `name`, `base`, `runtime`, `cpus`, `memory`, `disk`, `sdks`, `connections` and `actions` [S10]. A `read-only` attribute exists only for extra mounts of the mount interface, not for the project mount [S10][S2]. A workshop cannot exist without a project: launching ties the workshop to the project directory with a hidden `.workshop.lock` file, and starting the workshop mounts the project at `/project/` [S9].

### 6. `firewall.go` warns about a blocked bridge; it does not restrict a workshop (strong, source)

The file `internal/workshop/lxd/firewall.go` holds one exported function, `CheckBridgeFirewall`. It reads the host's nftables `ip filter` table and returns a warning when the FORWARD chain policy is DROP and no ACCEPT rule names the workshop bridge `workshopbr0`. It creates no rules and touches no workshop traffic. The warning names the likely cause and the fix: Docker (insert two rules in `DOCKER-USER`) or UFW (`ufw allow in on workshopbr0` plus two route rules) [S11].

The repository ships an integration test, `tests/main/firewall-docker/task.yaml`, that installs Docker CE on a clean host, expects the warning "firewall rules may be blocking network traffic on the workshopbr0 bridge ... Docker", applies the `DOCKER-USER` fix and expects the warning to clear [S12]. Canonical's own GitHub action applies the same fix on runners (`pierceFirewall("workshopbr0")`) [S17]. Two readings follow: Docker and Workshop on one host have a documented conflict; and Workshop offers no facility to narrow a workshop's egress. (Findings strong; the readings are inference.)

### 7. A workshop talks to the local LXD daemon only (strong for the code, moderate for the absence)

Every LXD connection in the backend is `lxd.ConnectLXDUnix("", nil)` or its context variant — the local Unix socket that the components page gives as `/var/snap/lxd/common/lxd/unix.socket` [S7][S18][S3]. The only remote connections are image servers: the default is `simplestreams:https://cloud-images.ubuntu.com/releases`, and an image source can also be a public LXD server (`lxd.ConnectPublicLXD`) with mutual TLS material read from `/var/lib/workshop/tls` (`server.crt`, `client.crt`, `client.ca`, `client.key`) [S19][S2]. Those TLS files serve image downloads, not workshop placement. We found no documented or coded way to run workshops on a remote LXD host; the multi-workshop and CI paths assume the local daemon [S24][S23].

### 8. Maturity: recent but before the first stable version (strong)

The releases list shows v0.9.11 published 2026-12-07, v0.9.10 on 2026-11-24, v0.9.9 on 2026-10-21 [S20]. The release notes set a biweekly cadence, semantic versioning, and "We only provide support for the latest versions"; 0.9.11 pairs Workshop with SDKcraft 0.9.5, states "Workshop requires LXD 6.10 or later", fixes virtual machine startup on ARM64 and stops virtual machines from starting automatically [S21]. The repository is GPL-3.0, written in Go [S22].

### 9. Workshop runs on a continuous integration runner (strong, documented)

"The launch-workshop action installs **Workshop** on a GitHub-hosted runner and launches an ephemeral workshop for the duration of a job." The page shows the smallest useful workflow — check out the repository, call `canonical/launch-workshop@v1`, run `workshop exec -- pytest` — plus a matrix over several workshops, a `cache` input for SDK mount plugs, and the advice to pin the action to a commit SHA [S23]. The action's source installs the `lxd` snap on channel `6/stable`, waits with `lxd waitready`, installs the `workshop` snap with classic confinement, then inserts the `DOCKER-USER` rules [S17]. So a workshop can be created and driven with nobody at the keyboard, on a throwaway host.

### 10. The virtual machine runtime changes the kernel, nothing else (strong, documented)

A definition can select `runtime: lxd-vm` instead of the default `lxd-container` [S10]. The page's own words: "Workshop can instead run it as a full virtual machine with a kernel of its own, which draws a harder boundary than a container can. Reach for a virtual machine when you want that boundary, or when the workshop itself has to run LXD containers and virtual machines." And the limit: "The boundary stops at the kernel: the project directory, including its `.git` directory, is still mounted read-write, and outbound network access is still open" [S8]. The security page repeats it: "A virtual machine changes the kernel, not the rest" [S2]. Virtual machine workshops support only the `mount` and `secret` interfaces, keep the runtime fixed at launch, are not restarted when the host reboots, and cost more memory and disk [S8]. In the source, the virtual machine path sets `boot.mode = "uefi-nosecureboot"` so SDKs can install unsigned kernels and kernel modules [S7].

## What this means for the design

All of this section is inference from the findings.

**A workshop is not a Boundary for an unattended run.** The Boundary's two hard requirements — a closed network and a copy of the branch — are exactly what a workshop refuses to give: egress is open and the project arrives read-write, with `.git` [S2]. Inside, everything runs as one passwordless-`sudo` user, the opposite of the launcher's capability-less `agent` user. A workshop is a boundary in the container sense; it is not a **Sandbox** in the Glossary sense, because nothing limits what its processes can write or reach. The product page's "sandboxed" [S1] should be read with that difference in mind.

**Way A (launcher inside a workshop) doubles the work and keeps the risks.** The workshop would add isolation of the host, not of the run; the network would still be closed only by our own nested layer, built inside a container whose nested-engine support is undocumented [S26]. The storage under the nested engine would be ZFS or Btrfs, where Docker has only the `zfs` driver as a documented ZFS path and Podman needs `fuse-overlayfs` [S13][S14][S16]. Docker on the host is already a documented conflict for the workshop bridge [S11][S12][S17]. The virtual machine runtime is the docs' own recommendation for running containers inside a workshop [S8], so a VM workshop is the closer variant of way A — but the docs name LXD there, not Docker or Podman, and a VM costs more memory, drops most interfaces, and does not survive a host reboot [S8]. The launcher gives its engine no folder of the computer ([ADR-003](../decisions/ADR-003-one-stream-for-the-input.md)), so nothing must be mounted from the user's computer into the nested engine. That removes the obstacle of the mount for way A; it does not prove that a nested engine works inside a workshop.

**Way B (an LXD engine) leaves Workshop out.** The technology under Workshop is LXD; Workshop reaches it only through the local Unix socket [S7][S3]. Driving LXD directly would put profile and network control — the control Workshop does not expose — in the launcher's hands, at the cost of rebuilding what Workshop already builds: base image management, cloud-init, per-user projects, snapshots [S3]. A separate clone for an unattended agent, which the Workshop docs advise [S2], is what the launcher already ships as a Git bundle.

**A third reading — the agent directly in a workshop — fails the Boundary test.** The mechanics exist: agent SDKs [S5], a CI action that runs commands with no person present [S23], `workshop exec` with a timeout [S25]. But open egress and a writable project make it an attended convenience, not an unattended Boundary.

## Disagreements and limits

- The product page says "LXD 6.8+ is a prerequisite" [S1]; the tutorial says "relies on LXD 6.10+" [S4] and the 0.9.11 release notes say "Workshop requires LXD 6.10 or later" [S21]. The two specific pages agree on 6.10; the product page lags. Flagged, not resolved.
- "Sandboxed" on the product page [S1] and open egress in the security policy [S2] differ in scope; the marketing word does not mean the Glossary Sandbox.
- The security page calls the Store's SDKs "generally reliable at this stage of development" — a vendor claim about its own Store [S2].
- Worktrees: the multi-workshop page offers worktrees for parallel agent work [S24], while the security page notes Git cannot run inside a worktree's workshop [S2]. The agent use is narrower than the first page suggests.
- Nothing was run. The Docker and Podman storage statements describe hosts; moving them inside a workshop container is inference.
- Docker and Podman documentation changes often; both were read from the `main` branches of their documentation repositories on 2026-12-29, not from a released version.

## To test ourselves

1. In a container workshop on a ZFS host and in one on WSL2 (Btrfs): install Docker and Podman, record which storage driver each picks (`docker info`, `podman info`) and whether a nested container starts.
2. Inside a workshop, run the launcher against the nested engine: does the iptables block work with NET_ADMIN inside a nested container, and does the launcher's closed-network self-check pass?
3. Repeat the first two tests in an `lxd-vm` workshop, and record the memory and disk cost.
4. Run a long headless command with `workshop exec -I` and record how the timeout and the output streams behave.
5. On a host where Docker also runs, launch a workshop, record the firewall warning [S11], and compare it with the fix the CI action applies [S17].

## Sources

All Workshop pages were read on 2026-12-29 as raw text taken from `https://ubuntu.com/workshop/docs/llms-full.txt`, which holds every page as Markdown; each row links the page's own URL (append `.md`, as the docs themselves advise [S5]). "Raw text" means a downloaded file, searched and read in the relevant parts, not a model summary.

| ID | Source and link | Date or version | How read | Type |
| --- | --- | --- | --- | --- |
| S1 | [Ubuntu Workshop product page](https://ubuntu.com/workshop) | Undated | Raw text (HTML read as text) | Vendor site |
| S2 | [Workshop: security policy](https://ubuntu.com/workshop/docs/security.md) | Undated | Raw text | Official docs |
| S3 | [Workshop: system components](https://ubuntu.com/workshop/docs/explanation/architecture/components.md) | Undated | Raw text | Official docs |
| S4 | [Workshop tutorial, part 1: get started](https://ubuntu.com/workshop/docs/tutorial/part-1-get-started.md) | Undated | Raw text | Official docs |
| S5 | [Workshop: Workshop and AI agents](https://ubuntu.com/workshop/docs/reference/ai-agents.md) | Undated | Raw text | Official docs |
| S6 | [Workshop: SDK concepts (SDK Store)](https://ubuntu.com/workshop/docs/explanation/sdks/concepts.md) | Undated | Raw text | Official docs |
| S7 | Workshop source: [lxd_backend.go](https://raw.githubusercontent.com/canonical/workshop/main/internal/workshop/lxd/lxd_backend.go) | `main`, at release v0.9.11 | Raw text | Source code |
| S8 | [Workshop: how to use virtual machines](https://ubuntu.com/workshop/docs/how-to/customize-workshops/use-virtual-machines.md) | Undated | Raw text | Official docs |
| S9 | [Workshop: projects](https://ubuntu.com/workshop/docs/explanation/workshops/projects.md) | Undated | Raw text | Official docs |
| S10 | [Workshop: workshop definition reference](https://ubuntu.com/workshop/docs/reference/definition-files/workshop-definition.md) | Undated | Raw text | Official docs |
| S11 | Workshop source: [firewall.go](https://raw.githubusercontent.com/canonical/workshop/main/internal/workshop/lxd/firewall.go) | `main`, at release v0.9.11 | Raw text | Source code |
| S12 | Workshop source: [firewall-docker test](https://raw.githubusercontent.com/canonical/workshop/main/tests/main/firewall-docker/task.yaml) | `main`, at release v0.9.11 | Raw text | Source code |
| S13 | Docker docs source: [select-storage-driver.md](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/storage/drivers/select-storage-driver.md) | `main` | Raw text | Official docs source |
| S14 | Docker docs source: [zfs-driver.md](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/storage/drivers/zfs-driver.md) | `main` | Raw text | Official docs source |
| S15 | Docker docs source: [btrfs-driver.md](https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/storage/drivers/btrfs-driver.md) | `main` | Raw text | Official docs source |
| S16 | Podman source: [containers-storage.conf.5.md](https://raw.githubusercontent.com/containers/storage/main/docs/containers-storage.conf.5.md) | `main` | Raw text | Source documentation |
| S17 | launch-workshop action source: [action.yaml](https://raw.githubusercontent.com/canonical/launch-workshop/main/action.yaml), [src/main.ts](https://raw.githubusercontent.com/canonical/launch-workshop/main/src/main.ts), [src/lxd.ts](https://raw.githubusercontent.com/canonical/launch-workshop/main/src/lxd.ts), [src/workshop.ts](https://raw.githubusercontent.com/canonical/launch-workshop/main/src/workshop.ts) | `main` | Raw text | CI action source |
| S18 | Workshop source: [lxd_backend_network.go](https://raw.githubusercontent.com/canonical/workshop/main/internal/workshop/lxd/lxd_backend_network.go) | `main`, at release v0.9.11 | Raw text | Source code |
| S19 | Workshop source: [lxd_base_manager.go](https://raw.githubusercontent.com/canonical/workshop/main/internal/workshop/lxd/lxd_base_manager.go), [dirs.go](https://raw.githubusercontent.com/canonical/workshop/main/internal/dirs/dirs.go) | `main`, at release v0.9.11 | Raw text | Source code |
| S20 | [Workshop releases, GitHub API](https://api.github.com/repos/canonical/workshop/releases?per_page=5) | Read 2026-12-29 | Raw JSON | Repository data |
| S21 | Workshop: [release notes](https://ubuntu.com/workshop/docs/release-notes.md), [v0.9.11 notes](https://ubuntu.com/workshop/docs/release-notes/v0.9.11.md) | 0.9.11, 2026-12-07 | Raw text | Official docs |
| S22 | [Workshop repository, GitHub API](https://api.github.com/repos/canonical/workshop) | Read 2026-12-29 | Raw JSON | Repository data |
| S23 | [Workshop: run workshops in GitHub Actions](https://ubuntu.com/workshop/docs/how-to/develop-with-workshops/run-workshops-in-github-actions.md) | Undated | Raw text | Official docs |
| S24 | [Workshop: multi-workshop patterns](https://ubuntu.com/workshop/docs/explanation/workshops/multi-workshop-patterns.md) | Undated | Raw text | Official docs |
| S25 | [Workshop: workshop CLI reference](https://ubuntu.com/workshop/docs/reference/cli/workshop.md) | Undated | Raw text | Official docs |
| S26 | [Workshop docs, full text of every page](https://ubuntu.com/workshop/docs/llms-full.txt) | Read 2026-12-29 | Raw text, searched in full | Official docs |

## Not verified

- The SDK Store itself: it answers only to the `sdk` CLI, which was not run. Whether it lists a Docker or a Podman SDK, and with which publisher, is unknown.
- The rendered pages of `docs.docker.com` were not opened; the Docker storage pages were read from the source repository `docker/docs` (`main` branch), so a released version may differ. The same holds for the Podman storage configuration, read from `containers/storage` (`main` branch).
- The LXD documentation on running Docker inside LXD containers was not consulted.
- Workshop source files not listed in the table were not read, among them the other files of `internal/workshop/lxd/` (profiles, projects, SDKs, snapshots, DNS, SSH) and the rest of the launch-workshop action source.
- The full documentation text was searched in full only for the terms named in the findings (Docker, Podman, nesting, privileged, remote, unattended, read-only, ZFS, Btrfs, virtual machine); pages outside those hits were not read.
