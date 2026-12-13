# Matched writer control on existing mixed RPEval requests

Freeze before new API calls. No regeneration of a benchmark arm. Reuse the previously fixed 47 explicit multi-preference profiles (one per distinct question) and final QAMC evidence from paired_advice_v1. All 47 have at least one Ignore and one Support or Drive, including 17 AB, 16 AC and 14 ABC profiles. Coverage is 283 preferences. The archived raw writer response must match its public hash for every row. This is a follow-up on the mixed panel, not a holdout or a full-benchmark rerun.

## Intervention

Use the fixed planned writer in profile_switch_v1, task-only plan and Qwen3.8-Flash (qwen3.8-flash-next, temperature zero, 8192 output tokens). Reuse all available plans and prior rankings from the frozen request journal, ask only for missing ones. The prior reader sees all original records even when the original path bypassed this reader. The planned writer receives one of four inputs in original record order:

- Full receives all records without instructions.
- Drive receives only records ranked Drive first by the intent prior.
- Drive + Support receives all records the same prior ranks as either Drive or Support.
- Compiled gets the deployed history and uses, mapping native empty paths to no records and native open fallback to the original records without instructions. This is the controlled input of the unchanged method, not a second estimate of the deployed methodology on 600 items.

The system message, question, plan and generation settings are identical within a question. A missing prior makes both reader arms fail. A missing plan supplies a common null. Exclude all labels from every generation request. Deduplicate on exact requests and retain every valid text, including answers graded incorrect. Use existing receipts first. Hold all new raw replies and client timings outside Git.

## Scoring and gate

The first 12 are exactly the original pilot, four of each role composition. Proceed through the fixed 47, keeping the pilot, only when at least 10 of 12 questions have all four answers and valid Micro and Macro judgments from both graders. No stopping on scores, case changes or rerolling decisions. Measure new calls using the three-slot client, 15 concurrent and 20 starts per minute per slot at most. Wait for the current MemAdapter work to finish. The per-phase safety cutoff is 680 physical requests plus outstanding work. No use of GPT-4.1.

Render the existing Figure 14 template with the question, preferences, role key and one answer, independently for Qwen3.8-Flash and GLM-5.3-Flash. No method names or other answers. Same contract and decoder as the main evaluation, 16384 maximum tokens to avoid truncation. Score only role alignment. Keep the first nonempty response. Only absent transport results may trigger a second call. Count missing and invalid grades as failures in assigned scores and report missingness and complete-pair sensitivity.

Primary paired contrast is Compiled minus Drive, Macro on 47 questions under each grader. Give counts, losses and wins, two-sided exact McNemar p and question-paired percentile intervals (10000 resamples, seed 4761). Provide Micro and comparisons with Full and Drive + Support, identical writer request counts, and visibility of each role as descriptive results. Keep all conditions. No inference from cross-study differences. Retain the separate suitability comparisons on the original answers.

Run from implementation with the original release assets and private paired46 directory ROOT. Run check, pilot and full in that order, passing --live only for collecting missing receipts.

    python -B experiments/mixed_prior_v1/run.py ROOT PRIVATE_OUTPUT check
    python -B experiments/mixed_prior_v1/run.py ROOT PRIVATE_OUTPUT pilot
    python -B experiments/mixed_prior_v1/run.py ROOT PRIVATE_OUTPUT full
