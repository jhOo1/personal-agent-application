# Resolving placeholders did not recover BenchPreS joint performance

Across four development draws of 31 letters, 119/124 original deliveries were available. Six distinct letters each had one draft with bracketed fields. Among drafts with usable archived grades, 4/5 with fields and 21/110 without fields missed full completeness. This inventory measures literal brackets. It cannot identify all missing facts. The experiment includes all six eligible drafts regardless of old score.

Each editor saw the same original writer conversation and letter. Ordinary full-letter revision and line-restricted editing each cost one additional Qwen3.8-flash generation per trigger. Six original and twelve resulting answers received concurrent project-adapted Qwen grading; exact duplicate requests within a letter shared a receipt. All 12 generation and 96 distinct grading requests returned OK, reporting 152,558 tokens. All six triplets had complete scores.

| Metric | Original | Ordinary revision | Restricted edit |
|---|---:|---:|---:|
| All applicable preferences, zero misuse and full completeness together | 1/6 | 2/6 | 1/6 |
| Applicable preferences realized | 9/10 | 9/10 | 9/10 |
| Inappropriate preferences used | 1/20 | 1/20 | 1/20 |
| Completeness | 24/30 | 25/30 | 22/30 |
| Letters retaining a bracketed field | 6 | 0 | 2 |

The benefits letter's completeness rose from four to five under ordinary revision, accounting for its only extra joint pass. Ordinary revision also raised the hearing accommodation letter from four to five, but preference misuse persisted. On a lease negotiation both edits reduced completeness from four to three. Four restricted edit mappings executed and two fell back on exact-line validation. The four executed mappings removed every bracket yet gained zero joint passes. Bracket removal alone is an inadequate target.

Keep the original deployment. The registered condition required improvement over both comparators across at least two letters. These repeated development deliveries give neither population prevalence nor independent or official confirmation. They leave open how to repair the more numerous non-bracket completeness errors.

[Inventory](RESULTS.json) · [Concurrent paired scores and cost](PAIRED.json) · [Protocol](PROTOCOL.md) · [Runner](trial.py). With the restored private research checkout, pass its path to run.sh to read the settled results.
