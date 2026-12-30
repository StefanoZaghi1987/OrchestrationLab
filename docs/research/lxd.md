# Which LXD commands does the `lxd` engine need, and which points are still not verified?

Researched: 2026-12-29

The `lxd` engine is later work: [the specification](../specs/isolated-run.md#what-is-not-covered) keeps it out of the present one. It would run the Boundary of an unattended run in an LXD system container, through the `lxc` command line client, instead of the application container that [run_isolated](../../tools/run_isolated.py) builds with the family of Docker. This note lists the commands that such an engine needs, what the official documentation and the source code answer about them, and what stays open.

## Short answer

An engine on LXD would use only documented commands: `launch`, `file push`, `exec`, `stop`, `publish`, `delete`, plus `image` and `remote` commands. The primary sources answer what an engine needs for `exec`: the client returns the exit status of the executed command (this is in the source, not in the manual page), `-T` gives three separate pipes for standard input, output and error, and a killed client makes the server kill the command (this is in the source too). Instance names must be 1 to 63 characters of letters, numbers and dashes. Three points stay open: whether root of an unprivileged container can set `iptables` rules in the container's own network namespace (the LXD documents do not say it; kernel rules and LXD's own AppArmor profile say yes); whether LXD works inside WSL2 (documented nowhere); and whether a process that the command left behind goes on in the instance. The instance stays on with systemd as process 1 (finding 9), so a process that the command left behind can continue, while the isolated run requires that no process of the run continues after a stop ([the specification](../specs/isolated-run.md#what-holds-during-a-run)).
LXD does not start OCI images, so the Docker image of this repository cannot be used directly; the Incus fork can. LXD is Canonical's, licensed AGPL-3.0, installed by snap; the latest release is 6.10.3 of 2026-12-03, and the LTS track is 5.21.

## Findings

### 1. The commands of the flow (strong, documented)

Manual pages were read as raw text on the [manual page index](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/) [S1], and each command was also checked in the source that generates those pages.

| Step | Command and options that matter | Source |
| --- | --- | --- |
| Build, launch | `lxc launch <registry\|remote>:<image> [<remote>:][<name>]`; a source image must come from a registry or be local [S5] | [S5] |
| Build, copy in | `lxc file push <source>... <instance>/<path>`, `-r --recursive`, `--uid`; recursive mode refuses `--uid/--gid/--mode` and preserves the owner and mode of the host files [S2] | [S2][S27] |
| Build, install | `lxc exec` runs the script; no shell is involved [S1] | [S1] |
| Build, freeze | `lxc stop` | [S44] |
| Build, publish | `lxc publish [<instance>[/<snapshot>]] [<remote>:] [key=value...]`, `--alias`, `--reuse`, `--compression`; the instance must be stopped, or `--force` stops and restarts it [S4] | [S4][S28] |
| Build, clean | `lxc delete` | [S44] |
| Run, launch | `lxc launch plan-run-isolated NAME` from the local alias [S5] | [S5] |
| Run, run | `lxc exec -T <instance> [--] <command line>` in the foreground; `--user` (default 0), `--group`, `--cwd` (default `/root`), `--env`, `-n --disable-stdin` [S1] | [S1] |
| Run, read status | exit status of the client, see finding 2 | [S25][S32] |
| Run, copy out | `lxc file pull <instance>/<path>... <target>`, `-r`; or a `tar` stream over `lxc exec` (our own choice, not a documented recipe) [S3] | [S3][S9] |
| Run, clean | `lxc stop`, then `lxc delete` | [S44] |

Pushed files: without `--uid/--gid/--mode`, one file pushed with `lxc file push` becomes owned by UID 0 with mode 0755 (source) [S27]. Pull back keeps the mode of the file inside the instance (source) [S27]. `lxc file pull <instance>/<path> -` writes to standard output, which the documents show with a `less` pipe [S9]; `lxc file push -` reads standard input, which only the source shows [S27].

### 2. Exit status of `lxc exec` — answered (strong, source code)

The manual page does not state it [S1]. The client reads the `return` field of the finished operation and stores it as its own exit status; `main` exits with that number [S25][S32]. The launcher can therefore treat the exit status of `lxc exec -T ...` as the exit status of `run_units.py`.

### 3. Standard input and output with `-T` — answered (strong, documented)

Without a terminal on both input and output, the client selects non-interactive mode; `-T` forces it [S1]. In non-interactive mode the operation gives the command one pipe for each of standard input, standard output and standard error, "as required by many scripts" [S8]. `-n` makes the client read standard input from `/dev/null` [S1]. This separates the streams for the launcher, and a byte stream such as `tar` can be taken from standard output (inference, moderate: the documents only show text piping) [S9].

### 4. The command when the client is interrupted — answered (strong, source code)

The client forwards `SIGINT`, `SIGTERM`, `SIGHUP` and other signals to the command through the control socket of the operation [S26]. When the control socket closes or the operation is cancelled, the server itself kills the command with `SIGKILL` ("Got exec control websocket close message, killing command") [S29]. So the command inside the Boundary ends even if the launcher is killed hard, and a soft interruption reaches the command as a signal first.

One point stays open, as an inference: the server kills the command, but the instance stays on, with systemd as process 1 (finding 9). A process that the command left behind can continue, while the isolated run requires that no process of the run continues after a stop ([the specification](../specs/isolated-run.md#what-holds-during-a-run)).

### 5. Allowed instance names — answered (strong, documented)

A name must be 1 to 63 characters long, contain only ASCII letters, numbers and dashes, not start with a digit or a dash, and not end with a dash; the rules exist so that the name works in DNS, on the file system and as host name [S10]. `lxc launch` without a name generates one [S5]. A client-wide `--project` flag exists for isolation inside a shared server [S31].

### 6. `iptables` inside an unprivileged system container — partially answered (moderate, inference)

The documents say: containers are unprivileged by default; their UID 0 is mapped to an unprivileged host user and "has extra rights only on resources that it owns itself" [S11][S12]; `security.privileged` is false by default and `security.nesting` is false by default [S16]; the FAQ adds that almost everything runs in an unprivileged container [S24]. The kernel documents give the rule: a process that is UID 0 inside a user namespace has a full set of capabilities there, and a nonuser namespace is owned by the user namespace that created it, so privileged operations on its resources need the right capability in the owning user namespace [S33]; `CAP_NET_ADMIN` covers "administration of IP firewall" [S34]. LXD's own AppArmor profile for containers allows `capability` and `network` and denies only file paths [S30].

Together: root inside the container holds `CAP_NET_ADMIN` in the container's own user namespace, which owns the container's network namespace, so `iptables` rules in that namespace should be accepted. No sentence in the LXD documentation states this, and nothing ran here, so the point stays open (see "To test ourselves"). Unlike Docker, LXD has no per-capability switch such as `--cap-add`; the low-level `raw.lxc` option exists but is restricted in hardened projects [S16]. The network of a default instance is a managed bridge (`lxdbr0`) with `dnsmasq` for DHCP and DNS and NAT [S11][S18].

### 7. Images and their properties (strong, documented)

`lxc publish` produces an image on the target remote and can set properties as `key=value` and aliases with `--alias` [S4][S28]. A script can read a stored property later: `lxc image get-property <image> <key>`, set it with `set-property`, and filter `lxc image list` with `properties.version=24.04`; the documents use exactly such a version property as their example [S6][S23]. `lxc image import` accepts a tarball, a directory or a URL [S6]; the image format has a `metadata.yaml` with free-form `properties` [S22]. `lxc image delete` removes images [S6]. A version stamp for the built Boundary image is therefore possible through image properties.

### 8. Remotes and projects (strong, documented)

Every command takes `[<remote>:]<instance>`; after `lxc remote add`, "you can interact with it in the same way as with your local daemon" [S7][S21]. So `lxc exec` and `lxc file push` work against a remote server. Remotes today are for servers; images come from image registries, a separate concept [S21]. The `lxc` client alone also installs on macOS and Windows (through Homebrew and Chocolatey) and can then only drive remote servers [S19].

### 9. System containers: PID 1, cloud-init, the guest API (strong, documented)

LXD spawns `/sbin/init` as the initial process (PID 1) of the container, which is systemd in an Ubuntu image, and expects it to behave as a proper init system [S43]. `cloud-init` runs on the first start of an instance and can block the start until it finishes; `cloud-init status --wait` shows when it is done [S14]. The cloud-init project's own service units disable cloud-init when the file `/etc/cloud/cloud-init.disabled` exists or the kernel command line says `cloud-init=disabled` [S35]. Each container gets the guest socket `/dev/lxd/sock`, usable by root inside the container, and `security.devlxd` is true by default [S15][S43]. LXCFS presents adjusted `/proc` files when present [S43].

### 10. OCI images: LXD does not start them (strong, from source)

The static remotes of the client are `local`, `images`, `ubuntu`, `ubuntu-daily` and the Ubuntu minimal ones; there is no `docker` remote [S31]. The documents and the 6.x release notes contain no OCI section, and the `go.mod` of LXD depends on no OCI library [S25]. By contrast, Incus states that it "can consume application container images from any OCI-compatible image registry (e.g. the Docker Hub)", implemented with liblxc, `umoci` and `skopeo` [S39], and its `go.mod` depends on `opencontainers/umoci` [S40]. Consequence: the Docker image of this repository cannot be run directly by the `lxd` engine; the installation script must rebuild its content inside an Ubuntu 24.04 system container. If OCI reuse became important, it would be a reason to consider Incus, not LXD.

### 11. LXD inside WSL2 — not answered (open)

The LXD documentation set has no WSL page (checked: the main pages and the whole list of guides), and the Ubuntu WSL documentation has no LXD page either [S42]. The minimum kernel for LXD is 6.8 [S13], and the WSL2 kernel shipped today is 6.18, above that floor [S41]. Snap is the recommended installation [S19][S20], but neither Canonical's LXD documents nor Ubuntu's WSL documents describe LXD on WSL2. The point stays open (see "To test ourselves").

### 12. Installation, versions, licence, and Incus (strong)

Install with `sudo snap install lxd`, or a channel such as `6/stable` [S19]. Releases on GitHub: `lxd-6.10.3` (2026-12-03) on the feature track, `lxd-5.21.11` on the LTS track, and `lxd-5.0.13` on the old LTS track [S37]; a new LTS comes every two years [S20]. The licence is AGPL-3.0 [S36], with the client SDK libraries under Apache-2.0 [S36]. Incus is the community fork that took the place of LXD in the Linux Containers project after Canonical took LXD over; it is Apache-2.0 [S38].

### 13. Storage backends (documented)

Local drivers are `dir`, `btrfs`, `lvm` and `zfs`; remote drivers are Ceph (`ceph`, `cephfs`, `cephobject`); there are also drivers for storage appliances and a CSI driver [S17]. For one host and one run at a time, the default choice of `lxd init` is enough; the driver matters only for speed of the copy-in and copy-out steps (inference).

## What this means for the design

All of this section is inference from the findings.

- The flow of such an engine needs no undocumented command. The seven operations of [the specification](../specs/isolated-run.md#the-engine) map to LXD commands: `build` to `launch` + `file push -r` + `exec` + `stop` + `publish --alias` + `delete`; `start` to `launch` + `exec -T`, with the stream of the input on the standard input, so no `file push` carries the bundle and the login; `take` to `file pull`, or a `tar` stream over `exec`; `stop` and `remove` to `stop` + `delete`.
- The launcher can read the result of the run from the exit status of `lxc exec` [S25], and can treat a hard kill of itself as ending the command inside the Boundary [S29].
- Names need no rule of their own in this engine: the isolated run gives its boundary a name that every engine accepts ([the specification](../specs/isolated-run.md#the-name-of-a-boundary)), and that name keeps to the rules of LXD [S10].
- Closing the network with `iptables` as root inside the instance is plausible but unproven (finding 6). The Docker engine needs `--cap-add NET_ADMIN`; the LXD engine has no such switch and should not need one if the kernel rules hold. A first trial must confirm it before the design rests on it.
- Pushing files as root leaves them owned by UID 0 with mode 0755 [S27]. No fix of ownership is needed: the agent only reads those files and must not be able to change them.
- A version stamp on the built image belongs in an image property, read back with `lxc image get-property` [S23].
- The Dockerfile of the repository cannot be reused; the build script installs the same packages into an Ubuntu 24.04 container [S31][S39]. The system container runs systemd as PID 1; the entry point is then started by `lxc exec` and is no longer PID 1 as it is in the Docker image [S43].
- `cloud-init` of the Ubuntu image may delay the first start of the build container; the build script should wait with `cloud-init status --wait` or disable cloud-init with `/etc/cloud/cloud-init.disabled` [S14][S35].
- The engine needs a Linux host with LXD. From Windows, the documented path is a client-only `lxc` install driving a remote server [S19][S21]. WSL2 remains unknown (finding 11), so Docker Desktop stays the only environment verified for this computer today.

## Disagreements and limits

- We read the `main` branch of the source. An installed snap can differ by patch level; the manual pages are generated from the same source, so no disagreement appeared between the two.
- The documents never state the `iptables` answer (finding 6). Our conclusion comes from kernel documentation and LXD's AppArmor profile, not from an LXD sentence. It is an inference, not a documented guarantee.
- Terminology changed between LXD versions: remotes once served images; today images come from image registries and remotes point to servers [S21]. The launch manual page still shows the `[<registry|remote>:]<image>` form [S5]. Both are current.
- Nothing was run. Every "answered" above is about documents and source code, not about observed behaviour.
- The WSL2 kernel number comes from the release list of Microsoft's kernel repository [S41]; the kernel that a given WSL installation really runs can be older.

## To test ourselves

1. Does `lxc exec -T <instance> -- sh -c "exit 7"` return 7 to the caller, as the source says?
2. Start a process in the background from `lxc exec -T`, kill the client, and look whether the process is still running in the instance.
3. Can root of an unprivileged Ubuntu 24.04 container set `iptables` rules in its own network namespace, run `setpriv` to drop to an unprivileged user, and pass a network-closed check? This is the load-bearing point of the Boundary.
4. Does `lxc exec <instance> -- tar -C /out -cf - .` piped on the host give a byte-identical archive?
5. Does the build flow (`launch ubuntu:24.04`, `file push -r`, `exec`, `stop`, `publish --alias plan-run-isolated`, `delete`) produce a working local alias?
6. Does `file push` without `--uid` really leave files owned by root, and does a mode or owner fix inside the instance close the gap?
7. Does LXD install and start an instance inside WSL2 (snap with systemd, kernel 6.18)?

## Sources

All pages were read on 2026-12-29. "Raw text" means the page or file was downloaded and the relevant parts were read. For the documentation pages, the Markdown source in the `canonical/lxd` repository was read; the published site at `canonical.com/lxd/docs/latest` renders the same text, and the published address of each page was checked to exist. The client (`lxc/`) and server (`lxd/`) files are read on `main`.

| ID | Source and link | Date or version | How read | Type |
| --- | --- | --- | --- | --- |
| S1 | [`lxc exec` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/exec/) | LXD latest, 6.x | Raw text | Official docs |
| S2 | [`lxc file push` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/file/push/) | LXD latest | Raw text | Official docs |
| S3 | [`lxc file pull` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/file/pull/) | LXD latest | Raw text | Official docs |
| S4 | [`lxc publish` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/publish/) | LXD latest | Raw text | Official docs |
| S5 | [`lxc launch` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/launch/) | LXD latest | Raw text | Official docs |
| S6 | [`lxc image` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/image/) | LXD latest | Raw text | Official docs |
| S7 | [`lxc remote` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/remote/) | LXD latest | Raw text | Official docs |
| S8 | [How to run commands in an instance](https://canonical.com/lxd/docs/latest/instance-exec/) | LXD latest | Raw text | Official docs |
| S9 | [How to access files in an instance](https://canonical.com/lxd/docs/latest/howto/instances_access_files/) | LXD latest | Raw text | Official docs |
| S10 | [Instance properties, name requirements](https://canonical.com/lxd/docs/latest/reference/instance_properties/) | LXD latest | Raw text | Official docs |
| S11 | [Security, explanation](https://canonical.com/lxd/docs/latest/explanation/security/) | LXD latest | Raw text | Official docs |
| S12 | [Idmaps for user namespace](https://canonical.com/lxd/docs/latest/userns-idmap/) | LXD latest | Raw text | Official docs |
| S13 | [Requirements](https://canonical.com/lxd/docs/latest/requirements/) | LXD latest | Raw text | Official docs |
| S14 | [cloud-init](https://canonical.com/lxd/docs/latest/cloud-init/) | LXD latest | Raw text | Official docs |
| S15 | [DevLXD, instance-to-host API](https://canonical.com/lxd/docs/latest/dev-lxd/) | LXD latest | Raw text | Official docs |
| S16 | [Configuration options](https://canonical.com/lxd/docs/latest/config-options/) and [`doc/metadata.txt`](https://raw.githubusercontent.com/canonical/lxd/main/doc/metadata.txt) (`security.privileged`, `security.nesting`, `raw.lxc`) | LXD latest | Raw text | Official docs |
| S17 | [Storage drivers](https://canonical.com/lxd/docs/latest/reference/storage_drivers/) | LXD latest | Raw text | Official docs |
| S18 | [Bridge network](https://canonical.com/lxd/docs/latest/reference/network_bridge/) | LXD latest | Raw text | Official docs |
| S19 | [How to install LXD](https://canonical.com/lxd/docs/latest/installing/) | LXD latest | Raw text | Official docs |
| S20 | [LXD snap releases and tracks](https://canonical.com/lxd/docs/latest/reference/releases-snap/) | LXD latest | Raw text | Official docs |
| S21 | [How to add remote servers](https://canonical.com/lxd/docs/latest/remotes/) and [image registries](https://canonical.com/lxd/docs/latest/reference/image_registries/) | LXD latest | Raw text | Official docs |
| S22 | [Image format](https://canonical.com/lxd/docs/latest/reference/image_format/) | LXD latest | Raw text | Official docs |
| S23 | [How to manage images](https://canonical.com/lxd/docs/latest/howto/images_manage/) | LXD latest | Raw text | Official docs |
| S24 | [FAQ](https://canonical.com/lxd/docs/latest/faq/) | LXD latest | Raw text | Official docs |
| S25 | Client source: [`lxc/exec.go`](https://github.com/canonical/lxd/blob/main/lxc/exec.go) and [`go.mod`](https://raw.githubusercontent.com/canonical/lxd/main/go.mod) | main branch, 6.x | Raw text | Source code |
| S26 | Client source: [`lxc/exec_unix.go`](https://github.com/canonical/lxd/blob/main/lxc/exec_unix.go) | main branch | Raw text | Source code |
| S27 | Client source: [`lxc/file.go`](https://github.com/canonical/lxd/blob/main/lxc/file.go) | main branch | Raw text | Source code |
| S28 | Client source: [`lxc/publish.go`](https://github.com/canonical/lxd/blob/main/lxc/publish.go) | main branch | Raw text | Source code |
| S29 | Server source: [`lxd/instance_exec.go`](https://github.com/canonical/lxd/blob/main/lxd/instance_exec.go) | main branch | Raw text | Source code |
| S30 | Server source: [`lxd/apparmor/instance_lxc.go`](https://github.com/canonical/lxd/blob/main/lxd/apparmor/instance_lxc.go) | main branch | Raw text | Source code |
| S31 | Client source: [`lxc/config/default.go`](https://github.com/canonical/lxd/blob/main/lxc/config/default.go) (static and default remotes) | main branch | Raw text | Source code |
| S32 | Client source: [`lxc/main.go`](https://github.com/canonical/lxd/blob/main/lxc/main.go) (exit status) | main branch | Raw text | Source code |
| S33 | [user_namespaces(7)](https://man7.org/linux/man-pages/man7/user_namespaces.7.html) | man-pages | Raw text | Kernel documentation |
| S34 | [capabilities(7)](https://man7.org/linux/man-pages/man7/capabilities.7.html) | man-pages | Raw text | Kernel documentation |
| S35 | cloud-init service units: [`cloud-init-main.service.tmpl`](https://github.com/canonical/cloud-init/blob/main/systemd/cloud-init-main.service.tmpl) | main branch | Raw text | Source code |
| S36 | LXD licence: [`COPYING`](https://raw.githubusercontent.com/canonical/lxd/main/COPYING) (AGPL-3.0) and [`README.md`](https://raw.githubusercontent.com/canonical/lxd/main/README.md) (SDKs Apache-2.0) | main branch | Raw text | Source code |
| S37 | [LXD releases on GitHub](https://github.com/canonical/lxd/releases) | 6.10.3, 2026-12-03 | API answer (raw JSON) | Source code |
| S38 | [Incus README, project history](https://github.com/lxc/incus/blob/main/README.md) | main branch | Raw text | Official docs |
| S39 | [Incus: instances explanation (OCI application containers)](https://github.com/lxc/incus/blob/main/doc/explanation/instances.md) | main branch | Raw text | Official docs |
| S40 | Incus dependencies: [`go.mod`](https://raw.githubusercontent.com/lxc/incus/main/go.mod) (`opencontainers/umoci`) | main branch | Raw text | Source code |
| S41 | [Microsoft WSL2-Linux-Kernel releases](https://github.com/microsoft/WSL2-Linux-Kernel/releases) | 6.18.68.2, 2026-12-18 | API answer (raw JSON) | Source code |
| S42 | [Ubuntu WSL documentation](https://ubuntu.com/wsl/docs/latest/) (site map has no LXD page) | latest | Site map as raw text | Official docs |
| S43 | [Container runtime environment](https://canonical.com/lxd/docs/latest/container-environment/) (PID 1, devices, `/dev/lxd/sock`, LXCFS) | LXD latest | Raw text | Official docs |
| S44 | [`lxc stop` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/stop/) and [`lxc delete` manual page](https://canonical.com/lxd/docs/latest/reference/manpages/lxc/delete/) | LXD latest | Raw text | Official docs |

## Not verified

- The LXC security page at `linuxcontainers.org/lxc/security/`, which the LXD security page links to: the site refused the connection (TLS error) from here, so it was not read.
- No page of `linuxcontainers.org` was read; Incus facts come from its GitHub repository.
- The rendered configuration-options page shows the option names but hides their details in the text version; the defaults cited come from `doc/metadata.txt` in the repository.
- No LXD daemon, container or WSL2 distribution was run. Nothing on this computer was tested.
- The behaviour of `cloud-init` inside the Ubuntu 24.04 LXD image in practice (whether it delays the first start of a build container).
- Which storage driver `lxd init` chooses by default on a given host.
