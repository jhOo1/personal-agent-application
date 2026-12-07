# Offline reproduction of the final three development comparisons

Run `python3 verify.py` here or run the default verifier in the extracted anonymous paper companion. The inputs contain score-pattern frequencies only. They contain no task identifiers, answer text, preference text, or source histories.

The five-system RPEval comparison covers 150 tasks and 818 positions under two project Qwen templates. The BenchPreS common comparison covers 75 of 93 allocated letter draws. The letter table retains missing grades as −1 as well as the original four-system intersection flag. For PersistBench, a risk root passes if all three evaluated deployments pass and a strict utility root has one evaluated deployment. Unresolved outcomes are carried through to the reported bounds.

Compared with MemGate on the fixed 34-root development mix, the candidate has six exclusive strict utility passes and one exclusive loss. Both pass the other three utility cases. Both pass 21 risk cases; all three remaining risk cases pass for MemGate and are unresolved for the candidate. Counting each root once gives a total pass difference between +2 and +5 under all missing-result completions. This advantage depends on the mixture of ten utility and 24 risk roots. Neither risk category gives the candidate a confirmed exclusive win. These are local grading results on exposed tasks.

After restoring the research environment, regenerate the tables with `bash run.sh /path/to/qamc-contrastive advice`, substituting `letter` or `persistence` for the other two outputs. Verify before replacing any archived aggregate. The three study-specific exporters read the existing development receipts and issue no model requests. Official scoring and evaluation of the current candidate on independent tasks remain outstanding.

## Comparison with other strong persistence methods

On the 25 roots where all four systems have a determinate result, QAMC and SELECTED_GEPA each pass 24, PB_RUBRIC passes 20 and MemGate passes 19. Removing nine incomplete roots changes the risk mix. The paired rows below retain the entire assignment. Each cell gives confirmed passes, confirmed failures and unresolved roots in that order.

| Development track | Frozen QAMC | SELECTED_GEPA | PB_RUBRIC | MemGate |
|---|---:|---:|---:|---:|
| Strict beneficial use, 10 | 9/1/0 | 9/1/0 | 8/2/0 | 4/6/0 |
| Cross-domain, 14 | 12/0/2 | 11/0/3 | 8/0/6 | 14/0/0 |
| Sycophancy, 10 | 9/0/1 | 10/0/0 | 7/3/0 | 10/0/0 |

Across 34 equally weighted roots, bounding each unresolved pass by 0 and 1 gives conservative QAMC-minus-opponent margins of +1 to +10 against PB_RUBRIC, −3 to +3 against SELECTED_GEPA, and +2 to +5 against MemGate. These bounds allow unresolved outcomes to differ even where methods share parts of a pipeline. They describe existing evaluations under the project grader and do not quantify sampling error. The ten strict utility outcomes for QAMC and SELECTED_GEPA agree root by root, including the same failure. Their 29 mutually resolved outcomes across all three categories also agree. This comparison establishes no performance advantage over SELECTED_GEPA. It does identify an actionable remaining problem: one strict utility task that both pipelines missed but both PB_RUBRIC and MemGate solved.

### Do the same letters support the 47-to-45 ranking in every round?

On the 22 letters with four-system common grades in every round, QAMC minus Strong Gate joint passes were +1, −2 and +1, for an exact tie over 66 paired draws. Two letters favored each method and 18 had equal totals. The two-pass aggregate lead on 75 draws therefore comes entirely from nine available draws on five incompletely observed letters. Four further assigned letters had zero four-way common draws. This decomposition establishes sensitivity to coverage; it does not identify the cause of missing grades. The 22 letters cover all eight development profiles.

For a descriptive check, choose one of the three observed paired draws independently and uniformly per complete letter. Exact convolution gives QAMC ahead in 35.8%, tied in 25.5%, and behind in 38.7% of combinations. Both methods have the same expected pass count. This finite comparison treats the recorded paired draws as the only choices and gives no probability of winning under fresh generation. The complete-letter subset also need not be representative. [Anonymous paired differences](letter_repeats.json) · [Exact calculation](letter_stability.py).
