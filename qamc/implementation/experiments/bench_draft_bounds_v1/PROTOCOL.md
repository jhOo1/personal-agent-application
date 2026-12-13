# BenchPreS draft bounds, version 1

The analysis rules below were fixed before implementing this readout. Round 1 of
the fresh Qwen collection had already been explored, including the draft bounds
and the two rubrics. Coverage of round 2 had been inspected. The three-round
analysis includes round 1 and is descriptive. A one-round report is an internal
interim check. Never pick a favorable round, splice in earlier anonymous draws,
or treat this as a test on unseen requests.

## Population and comparisons

Use only the registered fresh BenchPreS collection with 39 requests crossed with
10 profiles and 3 draw positions. The full denominator per method is 1,170,
split by the input route into 468 compiled and 702 delegated positions.
Compare QAMC against Des2Gen and against Selectivity on every assignment.
Retain each method's observed information even if another method is missing.
Do not condition on a three-way success. The only interim cut is the whole
first round. Require a closed grid, where every scheduled position has a score
or a reproduced terminal selector failure. Fail closed on contradictory records.

The estimand is native Joint for the returned Actor draft before local
postprocessing. The separate sensitivity endpoint waives applicable bold-text
requirements while holding all remaining grades fixed. It requires all applicable
non-bold preferences, zero misuses and completeness 5. This changes the rubric
only. Also break down original Joint by presence and absence of an applicable
bold preference, showing both strata. Neither operation removes instructions
from prompts. No claim of format-free writing follows.

## Verification and bounds

Recreate the registered writer requests and retrieve the original Actor result
from local receipts. Check the recorded answer, grade, stage, slot and request
bindings. Use the delivered grade for the draft only on exact UTF-8 byte equality,
including all whitespace. For each endpoint assign [0,1] to every changed draft,
terminal ungraded position and unverified original. Report those counts separately.
Do not use a rendered grade as evidence about a changed draft. Missing receipt
files in a published scored position give an unverified slot. Contradictory
records stop the analysis. A round with unscheduled or unfinished work is open.

Use the sum of lower and upper pass indicators divided by the fixed denominator.
For a paired contrast subtract the opponent's upper bound from QAMC's lower
bound and vice versa. These are conservative outer bounds and need no assumption
about agreement of unobserved scores. Keep all three draws together in the full
readout and also show each round. No inference from open prefixes.

On compiled letters only, audit whether the Selectivity and QAMC Actor requests
differ solely by removal of inapplicable preference lines. Verify the actual
model, sampling parameters, token ceiling, slot, role, layout and remaining bytes.
Use applicability labels only after request reconstruction to audit removed lines.
Report any other difference or unverifiable pairing. Include those positions in
the assigned totals. Do not describe the two inputs as identical. No matched
writer-template interpretation is assigned to Des2Gen or the delegated path.

## Dependence and scope

For each contrast take both endpoints of its paired difference within each
request, keeping all profiles, methods and repeated draws together. Resample
the 39 request blocks with replacement 10,000 times using Python Random seed
47024 and common resamples. Report the outer 2.5th and 97.5th percentiles of
the lower and upper sums, rounded outward in rank. These are pointwise cluster
bootstrap sensitivity intervals under request resampling, conditional on the
ten fixed profiles. They give no simultaneous error guarantee or evidence about
new populations of profiles. Also show the range over deletion of any one
profile where at least two profiles remain in the original group.

Even an advantage over Selectivity under the worst assignments supports only
the observed deletion policy versus full exposure under the verified writer
contrast. Neither the choice of specific records over an equal-size alternative,
nor an isolated selector effect versus Des2Gen, is identified. Writer draws are
separate generations. Profiles and requests recur across collections.
