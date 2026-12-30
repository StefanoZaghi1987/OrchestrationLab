# Contributing

Corrections, better sources and reports from real use are welcome. Open an issue first for a large change. There is an [issue form](https://github.com/StefanoZaghi1987/OrchestrationLab/issues/new/choose) for corrections, sources and reports.

## Useful contributions

- **A correction.** Name the page, the sentence and a source that shows the problem.
- **A better source.** A study on long work in an existing code base is especially valuable, because little evidence exists.
- **A report from real use.** Say which run shape you used, on what kind of work, what went well and what failed. Leave out private details. Failures are as useful as successes.
- **An adapter for another harness.** Follow the structure of [the Claude Code page](docs/harnesses/claude-code.md).

A security problem does not belong in a public issue with its details: see [SECURITY.md](SECURITY.md).

## Writing rules

The rules for content are in [AGENTS.md](AGENTS.md). They apply to people and agents.

## Research notes

One note answers one question and lives in `docs/research/`.

1. Use primary sources: official documentation, source code, papers, first-party posts. If only a secondary source exists, say so.
2. Read a source before you cite it. List what you found but did not read under "Not verified".
3. Say how you read it: raw text, or a summary made by a model.
4. State the strength of each finding: strong, moderate, weak, vendor claim or inference.
5. For a study, give models, tasks, size and who made it. Say how far it applies to long changes in existing code.
6. Look for evidence against your conclusion. "No good evidence found" is a valid result.

Structure: question as title, `Researched:` date, short answer, findings, meaning for the choice of a run shape, disagreements and limits, what to test, sources, not verified. Add the note to the table in [docs/research/README.md](docs/research/README.md).

## Checks

```shell
python tools/check_docs.py
python -m unittest discover tests
```

The first command checks links, citations, indexes and local paths. Both also run on every pull request, on Windows, Linux and macOS.

After a change in `docs/method/`, `docs/harnesses/`, `templates/` or a copied script, run `python tools/build_skill.py`. It updates the copies in `skills/plan-run/`. A test fails if they are old.

## Releases

A release is a tag on `master`. A [workflow](.github/workflows/release.yml) then runs all checks and publishes `plan-run.zip` with its checksum.

The version is only in `skills/plan-run/.claude-plugin/plugin.json`. Claude Code offers an update only when this number changes.

| Change | Number |
|---|---|
| A command, an option, a template field or a file name changes so that an open run or a script of the user can break | First: 2.0.0 |
| A new function, or a new rule of the skill | Second: 1.1.0 |
| A correction, or a clearer text | Third: 1.0.1 |

1. Raise the version, and add a section with the same number to [CHANGELOG.md](CHANGELOG.md).
2. Run the checks above, and `claude plugin validate --strict skills/plan-run`.
3. After the merge, when the checks on `master` have passed:

   ```shell
   claude plugin tag skills/plan-run --dry-run
   claude plugin tag skills/plan-run --push
   ```

   The tag has the form `plan-run--v2.0.0`.

   A release removes the earlier releases of the package, with their tags: only the newest one stays.

## Licence

Contributions are accepted under the [Apache-2.0 licence](LICENSE) of this repository.
