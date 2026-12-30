"""Count tokens and time of past Claude Code runs from their transcripts.

Reads only counters, times, model names and IDs. It never prints text from a
conversation, and it changes nothing. The transcript format is internal to
Claude Code and can change: when a record does not look as expected, the tool
stops instead of giving a wrong number.

Usage: python tools/measure_runs.py FOLDER... [--session ID] [--since T] [--until T] [--json]

FOLDER is the folder of one project in ~/.claude/projects. Give several folders
when the same project was used from several systems, such as Windows and WSL.
Exit code: 0 when done, 1 when nothing was found, 2 when the format is unknown.
"""

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

PAUSE = 600  # A gap longer than this, in seconds, is not active time.
TOKENS = ("input", "cache_write", "cache_read", "output")


class UnknownFormat(Exception):
    pass


def moment(text):
    """Return seconds since 1970. A time without a zone is local time."""
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def count(usage, key):
    # Some providers leave out the cache counters. The result says how often.
    value = usage.get(key, 0) if key.startswith("cache_") else usage[key]
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(key)
    return value


def read_file(job):
    """Return the calls, times, compactions and damaged lines of one transcript."""
    path, since, until = job
    calls, times, compactions, damaged = {}, [], set(), 0
    with open(path, encoding="utf-8", errors="replace") as lines:
        for number, line in enumerate(lines, 1):
            try:
                record = json.loads(line)
            except ValueError:
                damaged += 1
                continue
            try:
                kind = record.get("type")
                compaction = kind == "system" and record.get("subtype") == "compact_boundary"
                if kind not in ("user", "assistant") and not compaction:
                    continue
                time = moment(record["timestamp"])
                if (since is not None and time < since) or (until is not None and time >= until):
                    continue
                if compaction:
                    compactions.add(record["uuid"])
                    continue
                times.append(time)
                if kind == "user" or record["message"]["model"] == "<synthetic>":
                    continue
                message = record["message"]
                usage = message["usage"]
                call = (
                    message["model"],
                    count(usage, "input_tokens"),
                    count(usage, "cache_creation_input_tokens"),
                    count(usage, "cache_read_input_tokens"),
                    count(usage, "output_tokens"),
                    "cache_read_input_tokens" in usage and "cache_creation_input_tokens" in usage,
                )
                if not isinstance(message["id"], str) or not isinstance(call[0], str):
                    raise ValueError("id or model")
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                # The name of a missing field is safe to show. Other messages may hold content.
                reason = f"missing {error}" if isinstance(error, KeyError) else type(error).__name__
                raise UnknownFormat(f"{Path(path).name}, line {number}: {reason}") from None
            # One answer can fill several lines. Keep the fullest one.
            old = calls.get(message["id"])
            if old is None or fuller(call, old):
                calls[message["id"]] = call
    return calls, times, compactions, damaged


def fuller(new, old):
    return (new[4], sum(new[1:4])) > (old[4], sum(old[1:4]))


def active(times):
    times = sorted(times)
    return sum(b - a for a, b in zip(times, times[1:]) if b - a <= PAUSE)


def find_files(folders, sessions):
    """Return (path, role) pairs. Main sessions come first."""
    found = []
    for folder, path in ((folder, path) for folder in folders for path in sorted(Path(folder).rglob("*.jsonl"))):
        parts = path.relative_to(folder).parts
        if len(parts) == 1:
            role, session = "main", path.stem
        elif "subagents" in parts:
            role, session = "subagent", parts[parts.index("subagents") - 1]
        else:
            continue
        if not sessions or any(session.startswith(wanted) for wanted in sessions):
            found.append((path, role, session))
    return sorted(found, key=lambda item: item[1] != "main")


def measure(folders, sessions=(), since=None, until=None):
    files = find_files(folders, sessions)
    jobs = [(str(path), since, until) for path, _, _ in files]
    if len(jobs) < 20:
        results = [read_file(job) for job in jobs]
    else:
        with ProcessPoolExecutor(4) as pool:
            results = list(pool.map(read_file, jobs, chunksize=8))

    calls, times, compactions = {}, [], set()
    agent_seconds = damaged = 0
    active_sessions, active_subagents = set(), 0
    for (_, role, session), (found, file_times, file_compactions, bad) in zip(files, results):
        # A resumed or copied session repeats old answers: count each ID once.
        for name, call in found.items():
            old = calls.get(name)
            if old is None:
                calls[name] = (role, call)
            elif fuller(call, old[1]):
                calls[name] = (old[0], call)
        times += file_times
        agent_seconds += active(file_times)
        compactions |= file_compactions
        damaged += bad
        if file_times:
            active_sessions.add(session)
            active_subagents += role == "subagent"

    groups = {}
    without_cache = sum(not call[5] for _, call in calls.values())
    for role, (model, *tokens, _) in calls.values():
        group = groups.setdefault((role, model), {"calls": 0, **dict.fromkeys(TOKENS, 0), "largest_context": 0})
        group["calls"] += 1
        for key, value in zip(TOKENS, tokens):
            group[key] += value
        group["largest_context"] = max(group["largest_context"], sum(tokens[:3]))
    rows = []
    for (role, model), group in sorted(groups.items()):
        context = group["input"] + group["cache_write"] + group["cache_read"]
        rows.append({"role": role, "model": model, **group, "mean_context": round(context / group["calls"])})
    return {
        "sessions": len(active_sessions),
        "subagents": active_subagents,
        "first": iso(min(times)) if times else None,
        "last": iso(max(times)) if times else None,
        "active_minutes": round(active(times) / 60, 1),
        "agent_minutes": round(agent_seconds / 60, 1),
        "compactions": len(compactions),
        "damaged_lines": damaged,
        "calls_without_cache_counters": without_cache,
        "groups": rows,
    }


def iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec="seconds")


def show(result):
    print(f"Sessions: {result['sessions']} · Subagents: {result['subagents']} · Compactions: {result['compactions']}")
    print(f"From {result['first']} to {result['last']}")
    print(f"Active time: {result['active_minutes']} min · Sum over all agents: {result['agent_minutes']} min")
    if result["damaged_lines"]:
        print(f"Lines that could not be read: {result['damaged_lines']}")
    if result["calls_without_cache_counters"]:
        print(f"Calls without cache counters, counted as 0: {result['calls_without_cache_counters']}")
    head = ("role", "model", "calls", *TOKENS, "mean_context", "largest_context")
    table = [head] + [
        tuple(f"{row[key]:,}" if isinstance(row[key], int) else row[key] for key in head) for row in result["groups"]
    ]
    widths = [max(len(line[i]) for line in table) for i in range(len(head))]
    print()
    for line in table:
        print("  ".join(c.ljust(w) if i < 2 else c.rjust(w) for i, (c, w) in enumerate(zip(line, widths))))
    print("\nTokens are not cost: cache reads are much cheaper than output.")


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Count tokens and time of past Claude Code runs.")
    parser.add_argument("folders", type=Path, nargs="+", metavar="folder", help="folder of a project in ~/.claude/projects")
    parser.add_argument("--session", action="append", default=[], help="start of a session ID; can be repeated")
    parser.add_argument("--since", type=moment, help="first time to count, for example 2026-01-31T09:00")
    parser.add_argument("--until", type=moment, help="end of the period; fix it to get the same result twice")
    parser.add_argument("--json", action="store_true", help="print JSON")
    options = parser.parse_args(arguments)
    options.folders = [folder.expanduser() for folder in options.folders]  # Not every shell expands "~".
    for folder in options.folders:
        if not folder.is_dir():
            parser.error(f"not a folder: {folder}")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = measure(options.folders, options.session, options.since, options.until)
    except UnknownFormat as error:
        print(f"Unknown transcript format, nothing was counted. {error}", file=sys.stderr)
        return 2
    if not result["groups"]:
        print("No model calls found in this folder and period.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2)) if options.json else show(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
