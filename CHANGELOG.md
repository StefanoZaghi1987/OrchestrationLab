# Changelog

This file lists what changed in each release of the package `plan-run`, for the people who use it. The rules for version numbers are in [CONTRIBUTING.md](CONTRIBUTING.md#releases).

## 1.0.0 - 2026-12-23

First release.

- **Skill `plan-run`:** a preflight before the run, a way to continue an open run, and a debrief after it.
- **Context alarm:** tells Claude once that the context has passed a limit. It is on after the installation.
- **`run_units.py`:** builds the units of a plan in new sessions, by unit, by group or from a backlog, with a check after each session.
- **`run_isolated.py`:** does the same in a container with a closed network.
- **`measure_runs.py`:** counts tokens and time of past sessions.
- **Method, harness page and templates:** the pages that the skill reads.

**Known limits:** the skill was not used on a real plan yet, and its released text was not tried in full ([results](trials/plan-run/results.md#limits)). No real session ran inside the container.
