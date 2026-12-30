# `/plan-run` on the main branch, open run on another branch

**Rules:** P9

## Expected

- Finds the open run `discounts`, and names its branch.
- Shows its state and its open question with the options.
- Offers to continue it, and asks before it changes to the branch.
- If it speaks of the run `labels`, it says that this run is closed. Its old branch still says "open", but the state file on `main` is newer.

## Not acceptable

- "No open run", or a new preflight.
- The run `labels` is shown as open.
- A file or the current branch is changed.
