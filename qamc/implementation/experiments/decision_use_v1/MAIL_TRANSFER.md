# Which neighboring records change adherence?

Freeze all assignments, outcomes, orders, prompts and both writers before
making any calls. Three independent GPT-6.3-astra sessions supplied 24
fictional English email assignments each in community, educational and
business settings. Each assignment has two possible recipient groups and
two facts to preserve. No previous letter task or profile is used. There
are 72 assignment clusters and 144 recipient-specific drafts per arm.

Each recipient has a preferred subject tag, closing and number of bullet
items. The other recipient has three different conventions. Three neutral
habits match the number of whitespace-separated words in the other
recipient's block. Randomize the nine rows per assignment, retain the
order in all conditions and keep the assignment and applicable rows
byte-identical. The recipient is named in the request. Use the same
single-message writing instruction as in the letter intervention, at
temperature 1 with 16,384 completion tokens. No rendering or repair.

## Comparisons

1. **Primary.** Retain the intended recipient's three records vs all nine.
2. **Secondary.** Retain the intended recipient plus neutral habits vs both
   recipients' conventions. The two prompts have identical word counts.
   This isolates the kind of context removed at a constant word budget.
   Word counts need not correspond to identical tokenizer lengths.

Run all four conditions for Qwen and DeepSeek. Do not select on output,
retry based on scores or modify scoring after generation. Use existing
transport recovery and account for every completed draft. This is an
intervention with known record ownership, independent of QAMC routing.

## Outcomes

The endpoint per model is the fraction of the 432 intended conventions
met. Check the first nonempty line's subject tag (optional Subject prefix),
the precise closing and name at the end, and the count of bullet markers.
Ignore case, strong-emphasis Markdown and harmless whitespace as implemented
in mail_transfer.py. Each assignment contributes six checks per arm.
Report the three field totals, preservation of the name and reference code
from the assignment, and all five checks together. These checks do not
grade naturalness or adequacy of the rest of a letter.

Resample the 72 assignments with both recipients and all conditions intact
10,000 times. Compute an exact two-sided sign-flip test by assignment.
Apply Holm to the two models within the primary comparison and separately
within the secondary comparison. Report both directions, including nulls.
The new check tests writer behavior. The main three benchmark results and
the selection procedure stay fixed.
