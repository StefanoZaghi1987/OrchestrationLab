# Specification: the isolated run (`run_isolated.py`)

**Status:** released as 2.0.0. Tried on Windows with Docker Desktop, and in CI on Ubuntu: see [What is tested](#what-is-tested).

## Objective

An unattended run needs a [boundary](../../GLOSSARY.md): what the agent builds must not reach the files of the developer, other addresses than the model, or the credentials of Git. The launcher, `run_isolated.py`, gives a run that boundary. It sends the boundary a copy of the branch as a Git bundle, starts `run_units.py` inside, and brings the new commits back.

The launcher is built to work with more than one engine and from more than one place: Windows, WSL, a remote Linux server, and from inside a development container with a nested engine. Docker and Podman are its engines. LXD and others can follow. The start was tried on Windows, and in CI on Ubuntu: see [What is tested](#what-is-tested).

**Success** means:

1. A new engine is one line in a list. A program with another command line is also a new file. In both cases the launcher does not change.
2. The launcher gives the engine no folder of the computer. All that the boundary needs arrives as one stream, so an engine on another computer works the same way.
3. The login of the run is in no command line, in no setting of the engine, and in no file that the boundary keeps after the run starts. One way out stays: the agent can print the login into a log ([What is not covered](#what-is-not-covered)).
4. The pages say only what was really tried.

## Assumptions

1. The project uses Git 2.31 or later. The computer that starts the launcher has Python 3.9 or later and the command line of the engine. The command of `claude` gives the version of the boundary; without it, the boundary installs `latest`.
2. The boundary can run as root and close its own network. An engine that cannot give this cannot run the boundary: [rootless engines and Kubernetes](../research/container-engines.md).
3. The base image is Debian or Ubuntu. The boundary installs its packages with `apt-get`.
4. Claude Code is the harness. The login is the value of `CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY` in the environment of the launcher.
5. The check of the project runs in Linux, inside the boundary.

## The parts

| Part | What it is | What it knows of the engine |
|---|------|---|
| **Boundary** | What the engine runs and what keeps the run in: an image with its entry point `entrypoint.sh`. A closed network, a user `agent` without rights, protected folders | Nothing |
| [Engine](../../GLOSSARY.md) | The part of the launcher that starts and controls one kind of boundary | Everything |
| [Launcher](../../GLOSSARY.md) | `run_isolated.py`: the flow of a run, the Git bundle, the return of the commits | The name of the engine that the user chooses |

Engines whose programs share a command line form a **family**, and they share one file. There is one family: the family of Docker, with `docker` and `podman`.

The launcher gives the engine all that the boundary needs as one **stream**: its parts go in order on the standard input of the boundary.

```mermaid
sequenceDiagram
    participant L as Launcher
    participant E as Engine
    participant B as Boundary
    L->>E: build(base, version)
    E-->>L: image
    L->>E: start(name, image, values, arguments, stream)
    Note over E,B: login, empty line, bundle<br/>on the standard input
    E->>B: runs the image in the foreground
    B-->>E: exit code
    E-->>L: code
    L->>E: take(name, folder)
    L->>E: remove(name)
    L->>L: brings the commits to the branch
```

The decisions are in [ADR-002](../decisions/ADR-002-one-contract-for-every-engine.md), [ADR-003](../decisions/ADR-003-one-stream-for-the-input.md) and [ADR-004](../decisions/ADR-004-the-login-on-the-stream-in-memory.md).

## How the user calls it

From the root of the project, on the branch of the run:

```shell
python tools/run_isolated.py docs/runs/reports --check "npm test" --prepare "npm ci" --units 8 --minutes 480
python tools/run_isolated.py docs/runs/reports --check "npm test" --engine podman
python tools/run_isolated.py docs/runs/reports --collect
```

The options are on the [harness page](../harnesses/claude-code.md#a-run-in-a-container-with-run_isolatedpy).

The exit code is that of `run_units.py`, or 2 when the boundary cannot start.

## The boundary

There is one boundary for every engine. It knows no engine. Its rules are the contract between the engine and the steps below.

### Input

The boundary reads all that it needs from its standard input, in this order:

1. Zero or more lines `NAME=value`: the login of the run.
2. One empty line.
3. A Git bundle with the copy of the branch, until the end of the stream. Nobody counts bytes.

### Environment

The engine gives the boundary these variables. They hold no login.

| Variable | Value |
|---|---|
| `BRANCH` | The branch of the run |
| `ALLOW` | The names that the run may reach on port 443, separated by spaces: `api.anthropic.com`, `platform.claude.com`, then each `--allow-host` |
| `PREPARE` | The command of `--prepare`. It is empty when the user gives none |
| `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME`, `GIT_COMMITTER_EMAIL` | The name and the address that Git uses on the computer that starts |
| `DISABLE_AUTOUPDATER`, `DISABLE_TELEMETRY`, `DISABLE_ERROR_REPORTING` | `1`. The harness inside does not update itself and sends no telemetry |

### Order of the steps

| Step | What the boundary does |
|---|---|
| 1. Read | Root checks that the file system of `/run/login` is in memory and mounted `noexec,nosuid`, and makes the folder its own with mode 700. Then root reads the standard input: the login goes to `/run/login/login` and the bundle to `/in/project.bundle`. A line that does not match `^[A-Z_][A-Z0-9_]*=` stops the run |
| 2. Lock | `/in` becomes read-only. Only root can change it |
| 3. Clone | `agent` clones the bundle into `/work/project` and removes the remote `origin` |
| 4. Prepare | With an open network and without the login, `agent` runs `PREPARE`. It must change no file that Git does not ignore |
| 5. Names | Root finds the addresses of the allowed names and writes them to `/etc/hosts` |
| 6. Close | Root closes the network, for IPv4 and for IPv6 |
| 7. Check | A page at a fixed address cannot be reached, and the model can |
| 8. Make the harness ready | `agent` gets the project marked as trusted, and a copy of the plugin with the context alarm |
| 9. Run | Root reads the login, deletes the file, and starts `run_units.py` as `agent` with the login in its environment |
| 10. Save | While the run lives, a save every 20 seconds. After the run, the save in progress ends first, and one last save follows: the new commits go to `/out/result.bundle` and the log to `/out/run.log`. If a save fails, the earlier `result.bundle` stays |
| 11. End | The boundary exits with the code of the run. The changes that are not committed go to `/out/uncommitted.patch`; when the patch cannot be made, the boundary says so on its error output and still ends with the code of the run |

Rules for these steps:

- A problem before step 9 ends the boundary with the code 2 and a message `Cannot start: …`. A stream that ends before the empty line, or a bundle that does not clone, is such a problem.
- The boundary checks the network twice: nothing goes out to an address that is not allowed, and the model can be reached. If IPv6 is on and cannot be closed, the boundary does not start.
- Root works with a `PATH` that holds only the folders of the system. Every program that the entry point starts, also through `as_agent`, comes from one of them. So `PREPARE` cannot put another program in their place. The interpreter of the run is resolved before anything of `agent` runs. Only the environment of `PREPARE` and of `run_units.py` has the `PATH` of `agent`, because the harness of the agent is there.
- The image makes the folders `/in`, `/work`, `/out` and the user `agent`. `/out` belongs to root, with mode 700.

### What holds during a run

- Before step 9 the harness does not run. As `agent` run only the clone, `PREPARE`, the check of step 7 and the files of step 8. None of them has the login, and none can read `/run/login`.
- `agent` has no capability, can never become root, and cannot change the network rules.
- Only root reads and writes `/out`. Root never opens a file that the agent made: it reads a pipe.
- The network reaches only the addresses of the allowed names, on port 443. The addresses are read once, at step 5.
- The network closes after the preparation, because `PREPARE` needs it to install dependencies.
- DNS is refused on port 53, TCP and UDP, on every address alike, because a query can carry data out. No other port of the loopback interface is refused: the agent can have servers there.
- When the boundary ends or is stopped, no process of the run continues.

### What the boundary needs from an engine

An engine gives the boundary all this. [How the family of Docker does it](#the-family-of-docker) is below.

| Need | Why |
|---|---|
| Root can change the network rules of the boundary and can become `agent`. `agent` keeps no capability and can never become root | Root closes the network and starts the run as `agent` |
| The boundary has its own processes and its own network | One boundary cannot see the processes or the network rules of another boundary, or of the engine |
| No folder of the computer that starts is mounted, and no interface that controls the engine is inside the boundary | The agent cannot reach the files of the user, and cannot give orders to the engine. An engine on another computer cannot mount the files |
| A run cannot fill the computer with processes | One run cannot stop the others |
| A stop reaches the run, and no zombie process stays | A stop must end the run |
| The output of the boundary stays open while the boundary runs, also after the launcher ended | A write to a closed output would end the boundary |
| The file system that holds `/run/login` is in memory, and it is mounted `noexec,nosuid` | The login does not reach a disk of the engine, and the boundary checks both |
| `values` as environment, `arguments` after the image, `stream` on the standard input, and the exit code of the boundary | The input and the result of a run |
| `/out` can be copied after the end, also from a boundary that is stopped and not removed. A stop keeps the files | `--collect` after an interruption, or after the computer stopped |
| After the end or a stop, no process of the run continues | Nothing works on without its boundary |

## The engine

An engine is an object with these operations. [The contract is one for every engine](../decisions/ADR-002-one-contract-for-every-engine.md).

| Operation | Result |
|---|---|
| `build(base, version)` | Makes the image of the boundary from the base image and a version of Claude Code. Returns the ID of the image |
| `start(name, image, values, arguments, stream)` | Runs the boundary `image` with the name `name`, in the foreground. Returns the exit code of the boundary |
| `running(name)` | `True`: the boundary runs. `False`: it exists and does not run. `None`: it does not exist, or the engine does not answer |
| `stop(name)` | Stops the boundary and keeps its files |
| `take(name, folder)` | Copies `/out` of the boundary into `folder`, also from a boundary that is stopped |
| `remove(name)` | Removes the boundary |
| `log(name)` | The command that shows the output of the boundary, as one string, or `None` |

- `build` makes the image from the parts of the boundary: `Dockerfile` and `entrypoint.sh` in `HERE/container/`, `run_units.py` in `HERE/`, and `.claude-plugin` and `hooks` in `PLUGIN/`. `HERE` is the folder of the scripts and `PLUGIN` the folder of the plugin with the context alarm. Both are in `engines.py`.
- `build` returns an ID and not a tag, so a tag that moved in between does not matter. An image that the engine built before can be used again. Building again does not disturb a boundary that runs.
- `values` is a mapping. It is the environment of the boundary, and it holds no login.
- `arguments` is a list. It is what the boundary gets after the image: the folder of the run and the options that go to `run_units.py`. The boundary starts `run_units.py` with them.
- `stream` is an iterable of `bytes`: the parts of the standard input of the boundary, in order. The engine sends them in order and closes the input after the last one. The end of the input does not end the run.
- An interrupt of the stream or of the caller makes `start` end the process of the engine, and `start` raises the interrupt again.
- `DEFAULT_BASE` is the base image when the user gives none.

`start` shows the output of the boundary on its own output. When an operation cannot do its work, the result is one of these:

| Case | Result |
|---|---|
| The program of the engine is missing | Every operation raises `Stop(2, message)`, the error of `run_units.py` |
| `build` cannot make the image | `build` raises `Stop(2, message)` |
| `start`: the boundary ends before it read the whole stream | `start` returns the code of the boundary, and does not fail while the stream is still open |
| `take` cannot copy `/out` | `take` raises `Stop(2, message)` |
| `stop` or `remove`: the boundary does not run or does not exist | Nothing happens |
| `remove`: the boundary runs | `remove` raises `Stop(2, message)` |
| `running`: the boundary does not exist, or the engine does not answer | `running` returns `None` |

`ENGINES` maps the name of an engine to its module and its class. `select` makes the object, and the object has the name of its program: `DockerCommands("docker")`.

`select(name)` returns the engine with this name. An unknown name raises `Stop` with the list of the engines, `ENGINES`. The help of `--engine` names the same engines.

## The family of Docker

One class, `DockerCommands`, serves the programs that share the command line of Docker: `docker` and `podman`. Every class of a family has `Engine` as its base. `Engine` is in `engines.py` and gives `call(*arguments, **options)`: it runs the program of the engine, returns what `subprocess.run` returns with text, and raises `Stop(2, message)` when the program is missing.

| Operation | Command of the program |
|---|---|
| `build` | `build -q -t plan-run-isolated --build-arg BASE=… --build-arg CLAUDE_VERSION=… CONTEXT` |
| `start` | See below |
| `running` | `inspect -f {{.State.Running}} NAME` |
| `stop` | `stop -t 30 NAME` |
| `take` | `cp NAME:/out/. FOLDER` |
| `remove` | `rm NAME` |
| `log` | `PROGRAM logs NAME` |

```text
run -i --name NAME --cap-drop ALL --cap-add NET_ADMIN --cap-add SETUID --cap-add SETGID
    --cap-add SETPCAP --cap-add DAC_OVERRIDE --cap-add KILL --security-opt no-new-privileges
    --pids-limit 4096 --init --tmpfs /run/login:rw,noexec,nosuid,size=1m,mode=700
    -e KEY=VALUE ... IMAGE ARGUMENT ...
```

- `CONTEXT` holds `Dockerfile`, `entrypoint.sh`, `run_units.py`, `plugin/.claude-plugin` and `plugin/hooks`. The three files have the line ends of Linux.
- `start` mounts no folder, has no `-t` and no `-d`. The login is not in `-e`.
- The family meets the needs of the boundary so:

| Need | Flag |
|---|---|
| Root can change the network and become `agent` | `--cap-drop ALL` with the six `--cap-add` above, and `--security-opt no-new-privileges`. The entry point also takes every capability from `agent` by itself |
| A run cannot fill the computer with processes | `--pids-limit 4096` |
| A stop reaches the run | `--init` |
| `/run/login` is in memory | `--tmpfs /run/login:rw,noexec,nosuid,size=1m,mode=700` |

  The other needs hold for a container of this family without a flag: its own processes and its own network, no mounted folder, and `cp` from a stopped container ([container engines](../research/container-engines.md)). That nothing survives a stop, and that the output stays open after the launcher ended, is proved by [the test with a real engine](#tests).
- The codes 125, 126 and 127 mean that the program failed, so `start` returns 2. Every other code is the code of the boundary. When the program cannot reach its engine, it returns 1: then the launcher finds no boundary and no result, and stops with the code 2.
- `stop` ignores a command that fails: it raises no error and sends no message.
- `DEFAULT_BASE` is `node:22-bookworm`.

## The launcher

### A start

| Step | What the launcher does |
|---|---|
| 1 | Chooses the engine with `--engine` |
| 2 | Makes the checks of `run_units.py`: the files of the run exist, the branch is not the main one, nothing is uncommitted |
| 3 | Stops if there is no login, unless the arguments hold `--dry-run` |
| 4 | Stops if the boundary of an earlier run of this folder exists, or if `out/` still holds a file: use `--collect` first. Stops also if `out/uncommitted.patch` is still there: move or delete that file first |
| 5 | Cleans the exchange folder and writes `branch`, `engine` and `name` |
| 6 | Writes the Git bundle of the branch into the exchange folder |
| 7 | Builds the image |
| 8 | Starts the boundary with one stream: one line for each variable of the login, an empty line, then the bundle. The launcher sends it part by part |
| 9 | Collects the result |

- The launcher stops if a value of the login has a line break or a NUL character.
- A dry run needs no login. If the environment has one, the dry run sends it as a real run does, so that the user can try the whole road of the login.
- If step 8 is interrupted, for example with Ctrl+C, the launcher stops the boundary, collects the result, and then ends as every interrupted program does. The signals `SIGINT` (Ctrl+C), `SIGTERM`, `SIGHUP` and `SIGBREAK` get the handler that `run_units.py` gives its own sessions: the launcher ends with the code 128 plus the number of the signal, 130 for Ctrl+C, and prints no traceback. When such a signal arrives during the start, the boundary is stopped and the result is collected first.
- The computer does not sleep during steps 8 and 9 on Windows and macOS.

### `--collect`

| Step | What the launcher does |
|---|---|
| 1 | Reads the engine and the name of the boundary from the exchange folder. If the folder has no file `engine`, the engine is `docker`. If it has no file `name`, an earlier version started the run: the launcher stops and says to collect it with that version |
| 2 | Stops if the boundary still runs, and says how to read its output |
| 3 | If the boundary exists and does not run: copies `/out` into the exchange folder, then removes the boundary. If the copy fails, the boundary stays and the user can try again. If the removal fails, the launcher says so and goes on |
| 4 | Stops if there is no boundary and `out/` holds nothing: there is no run to collect, or the engine does not run |
| 5 | Adds the log of the run to `.git/run_units/<run>.log` and removes it from the exchange folder |
| 6 | Keeps `uncommitted.patch` until the user moves or deletes it, and says where it is. An empty patch is removed, and so is an empty `run.log` |
| 7 | If a session inside the boundary left the branch of the run, those commits wait in `refs/isolated/<run>-<sign>-other` |
| 8 | Brings the commits to the branch if the branch did not move on the computer that starts. The current branch gets them with a fast-forward that runs no Git hook. A branch that is not checked out is brought up to date without a checkout. If the branch moved, the commits wait in `refs/isolated/<run>-<sign>` and the launcher stops with the code 2. The launcher stops with the code 2 also when the exchange folder has no file `branch` |
| 9 | Empties `out/` of what is left, also a folder: a save or a copy that was interrupted leaves rests there, and the next start refuses a full `out/`. Only a patch that is not empty stays. A collect that stops with the code 2 leaves `result.bundle` for the next collect |

### The exchange folder

The [exchange folder](../../GLOSSARY.md) is `.git/run_isolated/<run>-<sign>/`.

| File | Content |
|---|---|
| `branch` | The branch of the run |
| `engine` | The engine that started the boundary |
| `name` | The name of the boundary |
| `in/project.bundle` | The copy of the branch |
| `out/` | What `take` copied: `result.bundle`, `run.log` and `uncommitted.patch` |

### The name of a boundary

The name is `plan-run-PROJECT-SIGN-RUN`.

- `PROJECT` is the name of the project, cut to 20 characters. `RUN` is the name of the folder of the run, cut to what is left.
- `SIGN` is 8 characters of the hash of the path of the repository, of the name of the computer, of the path of the folder of the run from the root of the project, and of the place of the Git folder of the [worktree](../../GLOSSARY.md) in the common Git folder. So two runs have different names when the path of their folder, their worktree, their repository or their computer differs, also when `PROJECT` or `RUN` was cut. Two worktrees of one repository, made with `git worktree`, share the common Git folder: their places in it give each run its own name and its own ref, so one cannot overwrite the other.
- A character that is not an ASCII letter, a digit or a dash becomes a dash, and the name does not end with a dash. This is the rule of the instance names of LXD: [lxd](../research/lxd.md).
- A part that is empty after the cleaning becomes `project` or `run`.
- The name has at most 63 characters.

### Where the launcher starts

The launcher runs where Python, Git and the command line of the engine are: on Windows, in WSL, on a remote Linux server, or inside a development container with a nested engine. The clone of the project must be on that computer.

With an engine on another computer, the connection must be encrypted: `ssh://`, or `tcp://` with TLS. With `tcp://` and no TLS, the login and the bundle travel unencrypted.

### In CI

The workflow `check` has the job `boundary`. It runs at every push and at every pull request, on Ubuntu, with `docker` and with `podman`. It runs `tests/test_boundary.py` with the variable `TRY_ENGINE`. The leg with `podman` runs the test as root: a boundary without root probably cannot close its network. The job does not block a pull request. A leg that passes is a try on a real engine: with it, the pages may say "tested" for that engine and that system.

## How to add an engine

1. **A program of a family that exists:** add one line to `ENGINES` in `tools/engines.py`, with the name of the program. The launcher does not change.
2. **A program with another command line:** write `tools/engine_NAME.py` with a class that has `Engine` as its base and the seven operations. Add one line to `ENGINES`, with its module and its class.
3. Add a new file to `EXACT` in `tools/build_skill.py` and to `tests/test_build_skill.py`. Run `python tools/build_skill.py`.
4. Give the boundary [what it needs](#what-the-boundary-needs-from-an-engine), and try the engine on the real one with `TRY_ENGINE`: see [Tests](#tests). Until the test passes, the pages say "not tested".
5. Name the engine where the engines are named: the harness page, `SECURITY.md`, `README.md`, [The family](#the-family-of-docker) and [What is tested](#what-is-tested) on this page, and the job `boundary`.

## What is not covered

- **What the agent can still do:** read the login of the run, and reach the model and each allowed name. Several names can share one address. The agent can also print the login: then it is in the log of the run and in the log of the engine.
- **The commands of the run itself,** `git` included, use the `PATH` of the image with `~/.local/bin` of `agent` first: a program that `PREPARE` puts there is found first by them.
- **A base image that does not keep its folders of system owned by root:** the `PATH` of root holds only those folders. If the image lets `agent` write one of them, `PREPARE` can put a program there.
- **A base image that the user does not trust:** its code runs as root in the boundary. The programs of the entry point and the interpreter of the run come from it.
- **A hostile program on the computer that starts the launcher:** the engine, `python`, `git` and the `claude` that names the version of the harness are trusted. The boundary cannot stop one of them.
- **An engine on another computer:** a copy of the branch is on that computer until the boundary is removed. The login is in the memory of that computer during the run.
- **Swap:** a file system in memory can go to the swap file of the computer when the memory is full. The login is also in the memory of the run, as every process holds its environment.
- **Two launchers at the same time:** two starts of the same repository and folder can pass the checks together. Both then end with the code 2, and nothing is lost.
- **A start from WSL, from a remote server or from inside a development container:** never tried. A development container is no boundary by itself: a Workshop mounts the project folder in write mode and leaves the network open ([Workshop](../research/ubuntu-workshop.md)).
- **Rootless engines:** nobody tried whether their boundary can close its network.
- **Other engines:** the launcher has no engine for LXD and for Kubernetes ([container engines](../research/container-engines.md)), and no login for a gateway or another provider ([model choice and gateways](../research/model-choice-and-gateways.md)). LXD starts no image of Docker, and a client of LXD that dies kills the command but leaves the instance on, so an engine for it needs its own answers ([lxd](../research/lxd.md)). nerdctl is left out: its manual describes `cp` only from a running container, and no remote client.
- **A network with IPv6:** the boundary closes IPv6 when the kernel has it on at the start, and it does not check again: a kernel that turns IPv6 on later is not covered. No network with IPv6 was tried.

## What is tested

Tried on Windows 10, with Docker Desktop 4.103.0, whose Docker Engine is 29.10.2, and in CI, on Ubuntu.

| Try | Result |
|---|---|
| [The test with a real engine](#tests), with `TRY_ENGINE=docker` or `TRY_ENGINE=podman` | The five cases pass on Windows with Docker, and in CI with Docker and with Podman: the boundary holds, with the road of the login; a dry run, twice on the same folder; an interruption; a killed launcher; a branch that moved. In the first case, the check inside cannot reach an address that is not allowed, cannot use DNS, cannot read `/out`, has no capability and cannot read the network rules. During the preparation it has no login and cannot read the file of the login. During the run it has the login, and no file outside `/proc`, `/sys` and `/dev` holds it |
| The whole suite without an engine, on this computer | It passes on Windows. It also passes in Linux, in the image `python:3.9-bookworm` (Python 3.9, bash 5.2.15), through Docker Desktop on the same computer: there the twenty-one cases in bash of the entry point run |
| The whole suite in Linux, with six versions of bash | It passes with bash 3.2.57, 4.0.44, 4.4.23, 5.0.18, 5.2.37 and 5.3.20: the `bash` of each image `bash:<version>`, with the Python of `python:3.14-alpine`. In every run the twenty-one cases in bash of the entry point run |
| `docker run -i` with 1 MB of binary data on the standard input | The data is identical. The run goes on after the end of the input. The exit code comes back |
| `docker stop -t 30` during that run, with `--init` | The process in the run gets the signal. The code comes back in 0.4 seconds |
| `--tmpfs /run/login:rw,noexec,nosuid,size=1m,mode=700` | The folder is in memory, mode 700, of root. The user `agent` gets "Permission denied" |
| A byte count with `head -c`, on Alpine | The last bytes are lost. A guess is that `head` of BusyBox reads past the count |
| Login, empty line, then the bundle, read with `read` of bash and `cat`, on Debian | Correct |
| `docker run` when the engine cannot be reached | The program returns 1 |

Not tested:

- An engine on another computer.
- A start from WSL, from a remote server or from inside a development container.
- macOS.
- A network with IPv6.
- A real session inside the boundary: every case of the test with a real engine is a dry run, and no model is called.
- A whole night.

## Structure

```text
tools/
  run_isolated.py          the launcher
  engines.py               the contract: Engine, ENGINES and select
  engine_docker.py         the family of Docker: docker, podman
  container/
    Dockerfile             the image of the boundary
    entrypoint.sh          the boundary
  build_skill.py           makes the copies in the skill
tests/
  test_run_isolated.py     the launcher, with an engine that is replaced
  test_engines.py          select
  test_engine_docker.py    the commands of the family of Docker, with a program that is replaced
  test_container.py        the parts of entrypoint.sh that read the input, close the network, save and start the run, in bash
  test_boundary.py         the launcher, the engine and the boundary together, on a real engine
  git_maintenance.py       the setting that keeps Git quiet in the temporary repositories of the tests
  test_build_skill.py
skills/plan-run/scripts/   copies of the scripts and of container/
```

## Commands

```shell
python tools/check_docs.py
python -m unittest discover tests
python tools/build_skill.py --check
```

The test on a real engine is off by default. It needs Docker or Podman, the network, and some minutes:

```shell
TRY_ENGINE=docker python -m unittest discover tests -p test_boundary.py
```

On Windows, set the variable in the shell before the command.

## Style

The scripts use Python 3.9 or later and only the standard library, on Windows, Linux and macOS. A comment says what the code cannot say about itself. `entrypoint.sh` runs with `set -Eeuo pipefail` and with bash 3.2 or later. A step that runs inside a substitution or a subshell reports its failure with `|| cannot_start`, because bash 3.2 cannot be stopped by the `ERR` trap there. Root never opens a file that the agent made.

## Tests

**Without an engine.** They run at every change, on three systems.

| File | What it proves |
|---|---|
| `test_run_isolated.py` | The flow of the launcher with a replaced engine: the commits come back, a branch that moved is not changed, a branch that is not checked out gets the commits, and the exit codes arrive as the engine gives them. A failed copy keeps the boundary, a hook from the boundary does not run, commits outside the branch are kept, and uncommitted changes wait. A failed save keeps the earlier `result.bundle`. An interrupt stops the boundary before it collects, also when the end of the boundary fails. A dry run needs no login, its empty log does not block the folder, and the computer is kept awake during the start and the collect, with `awake` replaced. Two folders with the same name have two exchange folders, a folder written differently is the same run, and a value of `--version` with other characters stops before the build. The stream holds the login, the empty line and the bundle, in this order, and no login when there is none. The exchange folder holds `branch`, `engine` and `name`. `--collect` works without `--engine`, for a folder without `engine`, and stops with a message when the file `branch` is missing. A file that `out/` still holds stops the next start, and so does a boundary that ended and copied nothing; a branch that cannot be brought up to date names the error of Git |
| `test_engines.py` | `select` returns an engine, and an unknown name stops with the list |
| `test_container.py` | In bash, the parts of `entrypoint.sh` that read the input, close the network, save and start the run. Each part takes its input as an argument, so the test needs neither `/proc` nor `iptables`: the input is read in order, a bad line stops, a stream that ends early stops, a `/run/login` that is not in memory or not mounted `noexec,nosuid` stops, a file of mounts that cannot be read stops, a step that fails stops with the code 2 and one message, a state of the project that Git cannot read stops with one message, a rule of the network that fails stops with the code 2 and one message, DNS is refused on port 53 only, and the rules with no address, the ones that IPv6 gets, refuse every way out. A value of the login arrives unchanged in the environment of the run, and the run alone has it. The code of a run that ends at once is kept, a signal during the wait does not change it, and a killed run gives 137. The loop of saves ends after the order to stop, with its save in progress finished, and a save that cannot make the bundle leaves no temporary file. A patch that cannot be made says so once, and the code of the run stays. The script passes `bash -n`. The test is skipped on Windows |
| `test_engine_docker.py` | The context of `build`. A missing program stops every operation with the list of the engines. The command of `start`: its name, its capabilities, no mounted folder, no login in `-e`. The stream arrives in order and is closed. A boundary that ends early gives its own code, and an error or an interrupt of the stream is raised after the input is closed and the child is ended. `running`, `stop`, `take`, `remove` and `log`; a command of `stop` that fails raises nothing. The codes 125, 126 and 127 give 2, and every other code stays |
| `test_build_skill.py` | The files of the skill, with the scripts and the container of the isolated run |
| `test_skill.py` | The scripts that the user starts answer `--help` from a copy of the skill |

**With a real engine.** `TRY_ENGINE` turns `test_boundary.py` on. Without the variable, the tests are skipped.

| Case | Expected |
|---|---|
| The boundary holds | A check inside the boundary, that tries to get out, cannot: reach other addresses, use DNS, read `/out`, get administrator rights, change the network rules. During the preparation it has no login and cannot read the login. During the run it has the login, and no file outside `/proc`, `/sys` and `/dev` holds it |
| A dry run | The whole flow with no session. The launcher ends with the code 0 and says that the run made no commit. A second dry run of the same folder then works |
| An interruption | After an interrupt, the boundary is stopped, what the run made is collected, no boundary is left, and no process of the run continues. A later `--collect` answers that there is no run to collect, with the code 2 |
| A killed launcher | After the launcher is killed, the boundary still runs and its output is still readable with `log(name)`. `--collect` finds the boundary. When the boundary is stopped, `--collect` brings the result back and removes the boundary |
| A branch that moved | The commits wait in `refs/isolated/<run>-<sign>`, and the launcher ends with the code 2 |

**By trial.** None. No model runs inside the boundary during a test.

## Boundaries

- **Always:** try the boundary on a real engine before a page says "tested". Keep the details of an engine out of the launcher and out of the boundary. Run both checks after a change. Run `python tools/build_skill.py` after a change to a copied script.
- **Ask first:** a new operation of the engine, a new option of the launcher, another part of the stream, a new mode.
- **Never:** give the login to the engine as an environment variable, or put it on a command line. Mount a folder of the computer in the boundary. Write "tested" where nothing was tried.

## To be confirmed

- The job `boundary` in CI does not block a pull request, although its legs pass. It will block when `continue-on-error` leaves the job.
- The sentence "Two launchers at the same time" of [What is not covered](#what-is-not-covered) says that both launchers end with the code 2. Only the second one does: it finds the name of the boundary taken, and the first goes on and ends with the code of `run_units.py`. The words are for the owner; the divergence is in the escalations file.

## Done when

1. The tests without an engine pass on Windows, Linux and macOS.
2. The test with a real engine passes with Docker on Windows.
3. The job in CI passes with Docker and with Podman on Ubuntu, and the pages say so.
4. The pages say only what was tried.
