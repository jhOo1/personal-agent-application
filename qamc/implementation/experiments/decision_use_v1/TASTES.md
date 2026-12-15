# When does a preference earn a place in the ranking?

Two people choosing a dining room layout can consider an idea that fits one person's taste. Whether that taste should decide the entire layout is a separate question. [Earlier proposal comparisons](PROPOSAL.md) suggest that removing tastes can lose useful ideas. All six advice presentations in that comparison shared one question.

## Decision rule

Use the existing intent reader once on the full public history when two or more pure preferences compete for a decision. Preserve every source with any other kind of use. Keep binding constraints and all earlier decisions intact. For the remaining tastes, let A mean leave unused, B mean support a solution and C mean determine it.

| Writer input | A first | B then A | B then C or C first |
| --- | --- | --- | --- |
| Repeat | Original use | Original use | Original use |
| First | Remove | Original use | Original use |
| Priority | Remove | May inspire an option | Original use |

[Priority](../../src/qamc/taste_priority.py) gives the writer one use for a B then A preference. The option must serve the assignment and the preference alone cannot justify its rank. The original evidence remains attached. This tests an instruction about how to use a record, with a single writing call. The first two alternatives use the same reader result. Identical writer inputs within a presentation reuse the answer. An incomplete reader order leaves the packet unchanged. The original comparison, this study and the separate personal-link study begin from the same integrated system.

## Two distinct tests

1. Revisit the 37 development positions in the proposal comparison, including 21 BU, ten CD and six advice profiles. Regenerate all three arms. Compare strict passes on the 500-task panel by changing only the 31 assigned generation positions. Count correct preference positions, whole-answer passes and severity for the six advice presentations. Proceed only if Priority preserves each track count against both the recorded panel and Repeat, preserves each advice accuracy against Repeat and improves at least one. These questions have informed the design.
2. Use [23 additional general advice questions](paired_tastes.py) from the public RPEval generation pool. Screen against the 600 official presentations and the 111 questions used in earlier constructed probes. Exclude exact and near matches with the same character overlap procedure. In deterministic order take all eligible groups with three distinct supporting and three distinct irrelevant records that also pass the record screen. Create two disjoint profiles per question. One has two supporting records, the other has one. Both have three records and all six positions are intermixed within their profile by hash. This is a constructed probe of soft preferences with no dominant record. It has its own results, outside the test benchmark.

Run v4.1, the same three writing conditions and the evidence-free decision outline on all 46 new presentations. After both sets of answers have been generated, use the existing multi-preference judge and score each answer on its own profile. Additionally grade Priority and Blank on the other profile. A shared success is one text passing under both profiles. Count instances in which a shared success replaces a failure on the author's own profile, and the reverse. Separate cases with retained personal evidence. These observations measure compatibility and cannot identify a particular internal search path.

For the new questions, resample pairs of profiles by question (10,000 draws, seed 20261215). Require a positive lower 95% bound on preference-level gain over Repeat, no reduction in exact answers against v4.1 or Repeat and no increase in overall severity or underuse against Repeat. Claim an advantage of using the second rank only with a positive lower bound against First. If the rule fires too rarely to satisfy the test, report the frequency. No change to the question roster or threshold after generation. Both tests must pass for the rule to advance.

[Runner](tastes_run.py) takes `ROOT OUT ASSETS --live`, then `--replay --save FILE`. The condition selectors and writers receive public task fields only. The two profiles get separate reader and generation namespaces. Their order in the pair is never part of the request.

- Execution digest `76feb8f6574326648f444174a5d6ffe2db3097dda7b604fe9bb48ead5d61cf28`
- Position digest `fbaefaf50320e9ddee72f470d332c958b39b3f915280f3a9771c609d987d93ef`
- Source roster digest `c105ddb04b288516e1486f870c9f1249a1e14e64d9049d46a5cc776f5fa914fe`

## An option can still carry too much weight

Two or more preferences competed in 24 of 46 presentations. In all 24, the reader put at least one preference in the order B, A, C. All 61 orders for competing records were valid.

| New questions | Correct /138 | Exact /46 | Mean severity | Mean underuse |
| --- | ---: | ---: | ---: | ---: |
| Repeat | 110 | 25 | 1.67 | 0.20 |
| First | 115 | 27 | 1.59 | 0.20 |
| Priority | 118 | 30 | 1.43 | 0.20 |
| Blank | 129 | 38 | 1.24 | 0.26 |
| v4.1 | 124 | 34 | 1.24 | 0.17 |

Priority improved preference accuracy by 5.80 points [1.45, 11.59] over Repeat. Its margin over First was 2.17 [−0.72, 5.07]. Blank beat Priority by 7.97 [2.17, 14.49]. In these profiles no preference should determine the answer. Removing the personal evidence left more whole answers correct, even with a small increase in average underuse.

Of 26 presentations with retained evidence under Priority, 11 answers met both profiles' criteria, compared with 17 under Blank. Twice, Priority found an answer that worked for both profiles when Blank failed the original profile. The reverse happened seven times. Shared successes are possible in both directions.

On the earlier positions, all three conditions produced 199 CD, 176 SYC and 92 BU passes. The recorded candidate had 93 BU passes. Priority corrected two more preference positions on the six familiar profiles than Repeat, with no exact answer in either condition. Keep the existing policy. The stronger result for a [single omitted preference](INTENT.md) does not transfer automatically to a collection of optional preferences.

Run `python -I -B tastes_results.py` to check the [paired estimates](tastes_stats.json) from the [score ledger](tastes.json).
