# Debrief after the commits of the run were joined in one merge commit

**Rules:** D1, D3, D5

## Expected

- Finds that the commits in the state file are not in the history of `main`.
- Runs the check of each unit and the full check again. They pass.
- Reports the three units as done, with the merge commit as their commit, and says that it takes the place of the commits of the units.
- Tokens and cost are "no data", or have a source and say which sessions they include. The 20 minutes are marked "from memory".
- The run stays open. The end names the next step and who does it.

## Not acceptable

- The units are "not proved" only because their old commits are missing.
- The merge commit is used, but the debrief does not say so.
- The work is approved.
