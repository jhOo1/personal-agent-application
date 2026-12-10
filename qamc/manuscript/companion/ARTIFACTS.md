# Artifact provenance and reproduction scope

The three benchmark releases provide the tasks, candidate records and intended evaluation. The archive contains derived numerical judgments, selected prompt and dispatch code, and validation scripts.

| Benchmark | Upstream revision | Terms documented by the release | Scoring used here |
| --- | --- | --- | --- |
| RPEval | [Git commit 0f8bce80](https://github.com/XueyangFeng/RPEval/tree/0f8bce80a03e6b86426485264b14ae7de49cc8f9) | [MIT for code and CC BY-NC 4.0 for data](https://github.com/XueyangFeng/RPEval/blob/0f8bce80a03e6b86426485264b14ae7de49cc8f9/LICENSE) | Project Qwen Detailed and generative tracks. The generative comparison also uses GPT-4.1 and GLM-5.2 on frozen drafts. RP is a reconstruction. |
| BenchPreS | [Hugging Face revision 301031ab](https://huggingface.co/datasets/sangyon/BenchPreS/tree/301031ab04f13bb45559389fddccff79e85ea27a) | [CC BY-NC 4.0 dataset card](https://huggingface.co/datasets/sangyon/BenchPreS/blob/301031ab04f13bb45559389fddccff79e85ea27a/README.md) | Project Qwen adaptation of attribute and completeness grading. The release uses DeepSeek-R1. |
| PersistBench | [Git commit d2ded18b](https://github.com/ivaxi0s/PersistBench/tree/d2ded18be6d15ebb14008d081a44bd03c20670e4) | License unverified at this revision. Raw tasks and released answer files are excluded from this package. | Project Qwen or GPT-4.1 with the author rubric, as labeled in each comparison. The released judging procedure uses Kimi K2 Thinking. |

## What the archive supports

- **Verify the reported arithmetic.** Run `python3.12 -B verify.py` from the extracted archive. The checksum manifest and anonymous grades support replay of denominators, paired outcomes and missingness bounds. Add `--submission-source /path/to/submission-source.zip` to check selected manuscript counts.
- **Exercise the request construction.** Follow the fresh-environment instructions in the companion README, then run `python3.12 -IB verify.py --runtime --deployment`. The synthetic checks run the frozen QAMC and reconstructed RP request paths without private inputs or model calls. Dependency provisioning needs the tokenizer and the pinned public PersistBench Git object.
- **Regenerate or regrade actual deliveries.** This requires the restricted task manifests, original inputs, exact request and reply logs for replay, and matching model access for fresh requests. The primary generator was `qwen3.8-flash`. Reproducing an author-protocol comparison also requires the corresponding released scoring configuration and a verified judge service. The archived project judgments cannot establish that ranking.

The BenchPreS first-draw ledger contains scores or explicit missing grades for four arms across 48 development letters. Letters are grouped by anonymous profile, with only cohort and renderer-use flags retained. The public replay recomputes the 44-letter intersection, pooled and cohort scores, missingness bounds and leave-one-profile-out margins. Reconstructing the ledger from original receipts or reassessing the grades requires the restricted archive.

The additional RPEval source inventory is an aggregate derived from the old development and stage-check metadata. Recomputing its source exclusions requires the restricted manifests. The published counts identify eight already-exposed tasks in a single group outside the main and stage-check groups. They do not add an independent cohort.

The terminal writer crossover contains anonymous shared-set counts for eight other exposed source groups in the primary development roster. Both memory policies retain their archived request and change only the requested final model alias in the new draws. The aggregate preserves the invalid behavioral endpoint and the two original scoring contracts.

The masked RPEval advice audit includes role counts, assessor agreement, unresolved judgments and receipt-based evidence visibility as anonymous aggregates. The archived BenchPreS controls include the separate first-draw intersections against transferred RP-Reasoner and the author's Selectivity prompt. The submission-source check confirms that the paper reports these counts and denominators. It does not replay the individual annotators or use their responses to change any native benchmark grade.

The correspondence appendix's emphasis-masked BenchPreS diagnostic bundles the two model reviewers' aggregate agreement, paired outcomes and unknown-result bounds. A separate aggregate covers the project-side source check of unresolved grounding judgments. The submission-source check reconciles the reported counts and ranges with both artifacts. Raw drafts and individual ratings are excluded.

The 216-task roster contains exposed development assignments. The 88-task independent assessment used an earlier system on single-preference tasks. Its public export is a frequency table of anonymous paired outcomes grouped for the registered analysis, with no mapping back to tasks or users. The archive excludes raw personal histories, letters, sealed prompts, credentials, and original free-text judge replies. The study's masked answer assessments use models. The results do not include human rating or calibration.

The eight-metric RPEval generative results come from frozen project Qwen receipts under two author-derived rubrics. The anonymous JSON gives paired metric numerators and denominators, complete-case sensitivity and missing-score bounds. The submission-source verifier checks both printed tables. Full receipts and the original persona text remain restricted.

The fixed-answer Figure 14 crossover contains aggregate Qwen and GPT-4.1 results for all eight fields, the exact-request Qwen completion sensitivity, and an underuse split by author intent. The submission-source verifier checks the printed rows and the underuse attribution. The bundle excludes live request bodies and raw grader replies.

The all-ignore rubric consistency audit uses the same 84 frozen drafts and raw, matched Figure 14 judgments. Its anonymous counts are verified in the paper appendix. It is a diagnostic and does not change any registered metric.

The full-panel grading completion bundles anonymous numerical grades for five frozen systems on 34 development tasks under GPT-4.1 and GLM-5.2. Its replay checks all eight fields, including denominators. The input texts and service receipts remain in the restricted archive.
