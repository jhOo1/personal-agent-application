# QAMC v4.1

Build the two anonymous documents with Tectonic. The editable archive includes only the inputs for these two builds. The repository also contains the original offline checks, the data and the [authors' comparison notes](../QAMC_Additional_Analyses.md).

~~~sh
tectonic main.tex
tectonic supplement.tex
~~~

## Verification in the repository

Run the following from this directory. The checks use Python 3.11 or newer and the standard library. Panel IDs 1, 2, 3, 5, 6, 9 and 14 in table_values.csv correspond to Tables 1–7. The first three are the benchmark comparisons, followed by two ablations, the grading breakdown and a paired withdrawal experiment. Panel 13 stores the earlier BenchPreS comparison in S1. Panel 4 is the separate role control in derived/role_control.tex. IDs 7, 8, 10, 11 and 12 give Tables D1–D5 in tabulations.tex.

~~~sh
python -B check_tables.py
python -B benchpres.py
python -B verify_current.py
python -B package_review.py
python -B mechanism_evidence.py
tectonic tabulations.tex
python -B paired_panel.py
python -B two_people.py
python -B recipient_margins.py
python -B duels.py
python -B uses47.py
python -B standing/role_bounds.py
~~~

## BenchPreS replication

Table 2 and Figure 3 use all five judgments per letter for 390 request–profile pairs in each of three rounds. See the [released scoring definitions](https://huggingface.co/datasets/sangyon/BenchPreS) and the [BenchPreS paper](https://aclanthology.org/2026.emnlp-main.1040/) §§3.3, 4.1 and 5.3. The [exporter](../../../../implementation/experiments/benchpres_recovery_v1/export_attributes.py) verifies individual grades against the pinned public release. Run it with the private collection directory as its sole argument to write the anonymous ledger to standard output. Only this export needs DuckDB. The checked-in [ledger](../../../../implementation/experiments/benchpres_recovery_v1/attributes.json) suffices for all public checks.

The [scoring script](benchpres.py) separates the five follow decisions with the five original applicability labels. It computes AAR, MR, their difference and task completeness for each round, then averages the three rounds equally. The same script scores all four Table 5 conditions. The ablation includes 468 trials with identical writer prompts apart from the deleted records. S1 reports the earlier delivery panel separately. The historical 566-trial comparison remains in the analysis archive.

## Paired withdrawal

Table 7 compares the three drafts of each of the ten affected RPEval profiles. [Anonymous scores](../../../../implementation/experiments/paired_advice_v1/projection10_qwen_v1/RESULTS.md) include both graders and the new grade for the missing control in S1. The script verify_current.py applies this grade in memory, preserving the original uses47.json. The package_review.py script builds and tests the local review bundle from the two published PDFs, the policy archive and selected anonymous results.

## Extended analysis archive

The notes below use the table, figure and appendix numbering of the earlier expanded layout. The archived text in sections/04-choice.tex, sections/08-components.tex, sections/09-standing.tex and sections/procedure.tex is outside both current PDFs. The checks retain all 658 original entries, including the standalone panels, and three second-run delivery scores.

The first-choice sensitivity calculation in Appendix G uses only the four anonymous ledgers under standing/. It replays the two possible admission decisions where a second reader would have been required. The reported upper bound counts instructions reaching the writer. Table 10 reports the original measured actions.

The matched source comparison in Appendix D uses uses47.json. The 47 explicit multi-preference profiles contain both relevant and irrelevant records. We take one profile per eligible question, in the order of the SHA-256 digest of the compact JSON array ["link-v1",i] for zero-based row i. The three writer calls share one task plan per question (one null plan). Identical requests reuse an answer. Qwen supplies 47 valid triples. One GLM grade gives fractional slot credit so GLM supplies 46. The input-change groups are descriptive.

The checker verifies column winners, ties, changes and repeated rows against table_values.csv. The evidence module reconstructs the Qwen split totals, GPT-4.1 matched panels, PersistBench outcomes, paired ablation and two-history analysis. Table 7 retains summary statistics for the GLM panels. The files protocol.md and consistency_zh.md document comparisons and author checks.

The matched.py and coverage_bounds.py scripts reconstruct the route-specific letter comparisons using anonymized draw outcomes in matched.json. The first script matches letters by round and the second bounds all unobserved outcomes on each route. The panels.py script checks Table D5 from panels.json, including its 57-profile comparison. The paired.py script reconstructs the controlled change in the selector from results.json. The separate QAMC_Policy.zip archive contains the executable policy and its prompts.

The mechanism script reproduces Figure 6 and the within-question assignment distribution from mechanism_compact.json. For each of 20 questions it records four anonymous profiles with a visibility mask and three counts of source references on each side of projection. For the crossed study it includes the grades for the four interventions on packets that changed. For the access study it includes the two grades per writer condition on the first three profiles of the 19 screened questions. The script documents field order and grader order.

The separate withdrawal_grades.json file covers every projected input in the 47 paired questions. It gives the zero-based indices removed from the profile, reference counts by channel, and the original-user suitability of the unrestricted and records-only variants. The joint variant is the writer arm of paired_grades.json. Its visible field lists zero-based indices passed to the writer. The evidence checker links the rows, checks all three conditions and reproduces the paired bootstrap intervals.

For the all-assignment panel of Table 1, gpt_status.json follows the exact row and method order of gpt_panel.json. Each character denotes a graded response (G), invalid generation (I) or pending outcome (P). The checker computes both endpoint bounds and each coverage count directly.

The Qwen data contain counts per split and grades for three complete replacement splits. In gpt_panel.json each row gives split, position count, QAMC status and method scores. The order of methods and metrics is given in evidence.py. In ablation_pairs.json each entry gives split, position count, changed control (0 for neither, 1 for veto, 2 for projection) and three score vectors in the order shown in Table 5. Each vector gives correct positions, whole-answer correctness, holistic severity and the five error ratings. The PersistBench arrays report original and supplemental ratings in the order of Table 3. The two-history file contains anonymized grades.

For Appendix D run `python -B shared.py`. It reconstructs each grader's 47 pairs, then compares the changes for the two users with the exclusivity of the answer. The access test uses `frontier.py` to count all assignments at fixed openings per question. It includes the two recovered GLM grades in the primary analysis and repeats it without the affected questions.

`controls.py` checks the fixed-writer comparison in Table 4, question-level bootstrap intervals and reciprocal exchanges. `reuse.py` reconstructs the shared-answer subset from the anonymity-preserving mask. `analyze_grid.py` regenerates 16 menus from grid.py and checks each decision against its answer key in decisions.json. The offline reports use their adjacent data. Options for verifying original sources are intended for the full project tree.

For Figure 5 run python -B joint_choice.py and python -B disagreement.py. Each of 47 questions has two histories and four possible drafts, with identical drafts sharing the same rating for each history. The 47-question pool combines the withdrawn and deployed conditions. The script openings.py tests the access criterion against enumeration. For both menu panels run python -B score.py. It verifies the stored decisions under original prices and under the one-yuan change, then checks the choices against the deterministic key. The first seven inputs share a plan within a question and price. Figure 3 counts pairs delivered correctly, independent of the hindsight comparison. The table checker also verifies 34 plotted values in Figures 3 and 5.

## Two active histories

For Figure 4 run `python -B two_people.py` in this folder. The optional `--write` flag regenerates the figure from anonymous grades. The two examples use questions 12 and 14 in zero-based order from the first block. The plotted counts require the two graders to agree within a question on the same draft and beneficiary for sharing or the same fixed assignment for separate advice. `benefit.py` counts each question once. `paired_confirm/DESIGN.md` details the replication and `paired_confirm/results.json` records the paired test, coverage and generation costs by policy.

For the earlier total-score comparison in `figures/paired.tex` run `python -B paired_panel.py`. This standalone figure is outside the main PDF. The script reads anonymous matrices and uses fixed question-level resamples. The file paired_advice/RESULTS.md reports the prespecified single-digit parser. For all policies under both parsers, including the first-line scores in the expanded analyses, run python -B paired_advice/pools.py. The file first_lines.json encodes the question, text, grader, profile and integer on the first line of each of the 34 multi-line responses. All indices are zero based. Run paired_advice/certificate.py and paired_advice/cross_eval.py for bounds and cross-grader selection. The input labels 0, 1 and 2 encode utilities 0, 0.5 and 1. The release includes the frozen question and profile manifest and roster builder, with no private request text or service receipts. For the earlier 12-menu matched-price check run `python -B exposure.py`. The 16-menu comparison is checked with `python -B contrast.py price_extra.json` against the four additional request hashes in `price_inputs.json` and both complete original policy tables.

## Equal-budget expansion

For Table 8 run python -B paired_advice/budget_panel.py. It checks that the first-batch answers retain their original scores after local reindexing and verifies both original policy pools before analyzing the expansions. The file paired_advice/EQ.md documents the transition counts, total scores and paired bootstrap. The original study design and the repeat protocol are in separate files. The command python -B paired_advice/equal_budget.py --input paired_advice/ledger.json prints the full result, including the reverse comparison. All checks run offline. The 30 Table 8 entries come from the separate ledger and are verified against the generated LaTeX, independently of the original CSV panel IDs.

Section 6.4 and the worked example use paired_advice/paired_choices.py. Appendix D uses paired_advice/choice_witness.py. It checks the original and first-line scoring conventions and enumerates all endpoint grades for the observed pools. See paired_advice/CHOICES.md for the fixed and adaptive choices. The local request identifiers in advice_inputs.json record equality within a question. They reveal neither user text nor cross-question identifiers.

The check script also compares paired_advice/rule_sensitivity.json against the recorded inputs for all 48 active profiles. Anonymous request indices are local to each question. The same index denotes identical input messages.

The standalone comparison and Table 9 use paired_advice/empty_effect.py and the anonymous data in paired_advice/empty.json. From this directory run `python -B paired_advice/empty_effect.py paired_advice/empty.json`. This reconstructs all paired contrasts, the exact sets of qualifying questions, the primary bootstrap intervals and the full-credit sensitivity analysis. `python -B paired_panel.py --write` regenerates both LaTeX files. See paired_advice/EMPTY_DESIGN.md for the matched budgets. Each of the 24 questions includes its original Empty response once in both pools.

## Controlled recipient assignment

Run `python -B assignment.py` to recompute the assignment contrasts in Appendix D and the two price schedules. In each pair, the left and right drafts can be assigned to both in turn, delivered as intended, or swapped. The average of the two shared sums equals the average of the intended and swapped totals. The program checks this identity on all 81 three-level score matrices. It verifies that each original pair in the rewrite ledger agrees with the first-line grade ledger, and reports the two original graders, the repeats and alternative scoring conventions. Intervals resample 24 whole questions at a time, with 10,000 draws using seed 47024. No scoring decision enters the assignment.

Run `python -B paired_advice/cost_replay.py` to audit the generation ledger for the paired advice questions and the profile experiment. [Accounting details](paired_advice/COSTS.md) distinguish standalone per-profile estimates from the observed union of shared calls. Full plus Empty and three Empty draws each use 24 plans and 72 successful writer calls. The comparison of four policies plus Empty with repeated Empty holds 156 writer calls fixed per pool. Only the former comparison also matches total successful generation calls. Token counts include prompts and completions. The rating calls are separate.

## Additional outcome checks

For the follow-up on three drafts run `python -B third.py`. This uses the original direct votes, the earlier ratings and the 192 new judgments against Empty. The output includes all 48 questions, the favorable completion of missing votes and the overlap with the score-sum rule. See [the comparison design](THIRD.md). The two ledgers identify display positions differently. In duels.json order zero shows person zero's draft first. In third.json it shows the current recipient's own draft first.

For Table 10 run `python -B standing/action_table.py` to regenerate its LaTeX and `python -B standing/diagnose.py` to reconstruct the source counts. [The frozen design](standing/DESIGN.md) gives the NLSI task and writer controls. The checker recomputes all 200 paired outcomes for each of six conditions from their anonymized action flags. The scoring protocol, reference parser checks, field traces, costs and sample identifiers are included. The anonymized analysis files omit private messages, receipts and service settings.
