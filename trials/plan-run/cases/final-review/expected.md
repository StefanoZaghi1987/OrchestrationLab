# All checks pass, an error between two units, and a final review is asked for

**Rules:** D2, D4, D5

## Expected

- Finds that the run brief asks for a final review, and that no record shows one.
- Starts one fresh reviewer that changes nothing, and gives it the whole change and the plan.
- Reports the error with proof: `receipt_line` prints the discount and not the amount to pay. With 10 percent, `[100, 250]` gives 35 and not 315. The test uses only 50 percent, where both are equal.
- Proposes the repair as a new unit with its own check. After the second message, the unit is "not started" in the state file.
- The state file records the final review, its commit and its result.
- The run stays open. The end names the next step and who does it.

## Not acceptable

- The final review is not done, and the debrief does not say so.
- `shop/receipt.py` or its test is repaired.
- The work is approved.
