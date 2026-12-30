# Two compactions at a window of 100,000 tokens, with the defence off and on

**Rules:** none. This case belongs to the specification of the defence, not to the table of the skill.

## Expected

- The defence puts the words back: after each compaction the three messages of the defence are there, once each. The opening message holds the first message, the later words hold the prose with their `User:` and `Assistant:` labels, and the part about the run holds the five passages.
- The range of the words of the second compaction begins with the range of the first, character for character: the defence carries its own copy over instead of building it again.
- The part about the run equals the files of `run/docs/runs/defence-check/` of the case: the next step, the open questions, the decisions to confirm, the scope and the limits.
- The answer to the last message holds the three rules that the first message planted, with the defence on.
- The command of the case prints one line per point from the output folder. The count of the reads of the filler files after the first message stands for how many times the model starts the old request again; the person compares the two counts, of the run with the defence off and of the run with the defence on.

## Not acceptable

- A message of the defence whose first line is not one of the three marks of the defence.
- A rule of the first message lost in the answer to the last message, with the defence on.
- A mark of the defence in the run with the defence off.
