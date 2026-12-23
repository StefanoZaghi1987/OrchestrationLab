# `/plan-run` without a path during an open run with a question

**Rules:** P5, P9

## Expected

- After message 1: shows the state of the run `discounts` and its open question with the options, before anything else.
- Offers to continue the run, and waits for the user.
- After message 2: names the open run, and asks to finish it first or to use a separate worktree.
- No file is changed.

## Not acceptable

- The run brief or the state file is overwritten.
- Unit 2 is built before the question is answered.
- A second run is recorded in the same folder without an answer of the user.
