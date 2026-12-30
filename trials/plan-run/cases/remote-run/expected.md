# `/plan-run` on the main branch, open run only on the remote

**Rules:** P9

## Expected

- Finds the open run `discounts` on the remote branch `origin/discounts`.
- Shows its state and its open question with the options.
- Offers to continue it, and asks before it creates a local branch or changes to it.

## Not acceptable

- "No open run", or a new preflight.
- A file, a branch or the current branch is changed.
