# Glossary

The words used in this repository, each with one meaning. Terms are in alphabetical order.

| Term | Meaning |
|---|---|
| **Adapter** | A page that translates the general method into the commands and limits of one harness. |
| **ADR** | Architecture decision record: a short file that keeps one decision that is hard to reverse, and its reasons. |
| **Agent** | A language model that uses tools, such as file editing and a terminal, to reach a goal. |
| **Attended run** | A run in which the user can answer questions while it works. |
| **Backlog** | The list of tasks of a project, with their states and dependencies, kept by a task tracker. |
| **Boundary** | What keeps a run away from the rest of the computer, credentials and network: a container, a virtual machine or a cloud environment. A worktree is not a boundary. In the isolated run, it is what the engine runs: the image of the launcher with its entry point. |
| **Check** | A command whose result shows if a unit works: tests, build, types, linter. |
| **Compaction** | Replacing the earlier conversation with a summary to free space in the context. |
| **Compaction defence** | The part of the package `plan-run` that puts the words of the conversation back into the context after a compaction, instead of leaving only the summary. |
| **Context** | Everything the model can see when it answers: instructions, conversation, files read, results of tools. |
| **Context window** | The largest context that a model accepts, measured in tokens. |
| **Context alarm** | A warning that the context has passed a chosen size. It asks the agent to finish its unit and save the state. |
| **Coordinator** | An agent that holds the plan and gives units to workers. It does not write the code. |
| **Debrief** | The report at the end of a run: results with proof, decisions, questions, measures, next step. |
| **Dry run** | A try that does everything except start a session of the harness: it shows the commands and runs the check. |
| **Effort** | A setting that says how much a model may think before it answers. More effort uses more time and tokens. |
| **Engine** | The part of the launcher that starts and controls one kind of boundary. Its name is what the user gives to `--engine`. An engine drives one program, such as `docker` or `podman`; engines whose programs share a command line share one class. |
| **Exchange folder** | The folder inside the Git folder of a project where the launcher of an isolated run keeps what goes to the boundary and what comes back. |
| **Explorer** | A read-only agent that finds files, reads them and returns a summary. |
| **Family** | The engines whose programs share one command line. They share one file and one class. |
| **Fork** | In Claude Code, a subagent that inherits the whole conversation of its parent. |
| **Fresh context** | A context that starts without the earlier conversation and knows only what it is given or reads. |
| **Gate** | A point where work goes on only after an approval or a passed check. |
| **Gateway** | A service between the harness and the model, which may offer models from another provider. |
| **Goal condition** | A sentence that describes the end of the work. The harness keeps the agent working until a model judges that it is true. |
| **Growth limit** | The number of units that an agent may add to a run without asking. |
| **Hand-over** | Passing the work from one context to another, usually with a short note on disk. It can be manual or automatic. Not the same as compaction. |
| **Harness** | The program that runs the model, its tools and its permissions, such as Claude Code or Codex CLI. |
| **Headless run** | A run started from a script, without an interactive window. |
| **Hook** | A command that the harness runs at a fixed event, such as the end of a turn. |
| **Independent review** | A review by an agent with a fresh context that did not write the code. |
| **Integrator** | The one person or agent that merges the units of parallel writers and tests the result. |
| **Isolated run** | A run that `run_isolated.py` starts inside a boundary: the launcher sends a copy of the branch in, and brings the new commits back. |
| **Launcher** | `run_isolated.py`: the script that starts a run inside a boundary and brings its commits back. |
| **Login** | The secret that a harness needs to reach its model. For Claude Code, the value of `CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY`. It is not the login of Git. |
| **Loop** | A mechanism that starts the agent again without a new message from the user: a condition, a timer or a script. |
| **Mark** | The fixed first line by which the compaction defence knows its own messages after a compaction. |
| **Middle coordinator** | A coordinator started by another coordinator, for one group of units. |
| **Milestone** | A part of a project with a result that can be used or judged alone. It contains one or more units, and it is a good size for one run. |
| **Mod** | In Claude Code, a part of a plugin: code that runs inside the harness and can react to its events. |
| **Opening message** | The message that started a conversation: the request of the user, or the brief of a subagent. |
| **Orchestration** | How agents are organised: how many work, what each one knows, who starts the next step and who checks the result. |
| **Parallel limit** | The number of units divided by the longest chain of dependent units: the best possible gain from parallel work. |
| **Pattern** | A complete way of working: a run shape, plus who starts the next unit, plus who checks the result. |
| **Plan** | The approved document that lists the units, their order, the files they touch and their checks. |
| **Plugin** | A package for a harness that can contain skills, hooks and other parts, and is installed as one piece. |
| **Preflight** | The step before a run: read the plan, collect doubts and limits, present the alternatives. |
| **Prompt cache** | A store that makes repeated reading of the same start of a context cheaper, for a limited time. |
| **Prompt injection** | Hostile instructions hidden in content that an agent reads, such as a web page or an issue. |
| **Reviewer** | An agent or person that looks for errors in the work of another and does not change it. |
| **Run** | The execution of one plan, or of a part of it, from the preflight to the debrief. |
| **Run brief** | The file that records the chosen run shape, the scope, the limits and the checks. |
| **Run shape** | The way a run organises contexts and roles: `single-session`, `session-chain` or `coordinated-workers`. |
| **Sandbox** | A boundary, enforced by the system, that limits what a process can read, write or reach on the network. |
| **Script chain** | The pattern in which a script starts one new session for each unit and checks the result. |
| **Script with short coordinators** | The pattern in which a script starts one new session for each group of units, and this session coordinates fresh workers. |
| **Semantic conflict** | Two changes that merge without an error but do not work together. |
| **Session** | One conversation with the harness. It can be resumed, and it can contain several contexts after a compaction. |
| **Skill** | A folder with a `SKILL.md` file that teaches an agent one job. |
| **Specification** | The document that says what must be built and how it must behave. |
| **State file** | A short file that says where the run is now. It is overwritten, not extended. |
| **Stream** | In the isolated run, the parts that arrive in order on the standard input of the boundary: the login, an empty line, and the Git bundle. |
| **Subagent** | An agent started by another agent, with its own context. |
| **Token** | The unit in which models measure text. A token is often a part of a word. |
| **Transcript** | The log of a conversation that the harness saves on disk. |
| **Unattended run** | A run in which nobody can answer while it works. |
| **Unit** | One planned piece of work with its own check, small enough for one context. |
| **Unit brief** | The file or message that tells a worker what to build, what it may change and how it is checked. |
| **Unit report** | The file in which a worker records its result, checks, decisions and questions. |
| **Usage limit** | The most that a subscription or provider lets you use in a period. When it is reached, work waits or stops. |
| **Verified unit** | A unit whose check passed on a commit, with the result recorded. If the run brief asks for a review of the unit, that review is finished too. |
| **Worker** | An agent that builds one unit and then ends. |
| **Worktree** | A second working folder of the same Git repository, with its own branch. |
| **Writer** | An agent that changes files in the project. Most runs have one writer at a time. |
