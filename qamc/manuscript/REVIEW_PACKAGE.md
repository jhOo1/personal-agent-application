# ACL 2027 review package

The final eligible ARR deadline for ACL 2027 long papers is January 4, 2027 at 23:59 AoE, or January 5 at 19:59 in Shanghai. The ARR schedule lists January 6 for designated-contributor registration and March 15 for ACL venue commitment. The Responsible NLP checklist is a separate submission form due within 48 hours of the paper deadline. [ACL 2027 main call](https://2027.aclweb.org/calls/main/) · [ARR schedule](https://aclrollingreview.org/dates)

## Files

| File | Use in review |
| --- | --- |
| [submission.pdf](submission.pdf) | Anonymized long-paper draft, with the required limitations section immediately after the conclusion and a two-column appendix |
| [submission-source.zip](submission-source.zip) | LaTeX, BibTeX and editable vectors, with the pinned official ACL style files listed in the build instructions |
| [review-preview.png](review-preview.png) | Rendered pages 1, 2, 4, 5, 6, 8, 9 and 11 showing figures, results, limitations and rubric sensitivity |
| [qamc-arr-software.zip](companion/qamc-arr-software.zip) | ARR software upload with inference code, runtime prompts, documentation and replay scripts |
| [qamc-arr-data.zip](companion/qamc-arr-data.zip) | Separate ARR data upload with derived, anonymous outcomes |
| [companion/ARTIFACTS.md](companion/ARTIFACTS.md) | Pinned upstream releases, grading distinctions, access and reproduction scope |

The combined [local companion ZIP](companion/qamc-companion.zip) reconstructs the same tree for local use. For review, upload the software and data ZIPs separately. The submitting authors can use the LaTeX ZIP for editing. Reviewers only need the PDF and any optional review archives selected for upload. [ARR instructions on supplementary material](https://aclrollingreview.org/cfp#optional-supplementary-materials-appendices-software-and-data)

In a fresh directory, the anonymous source and evidence archives have no repository-owner handle, local username path or common credential strings in their member contents. The PDF author metadata is blank. The paper text should be understandable without opening the supplementary archives. Raw benchmark histories and prompts, original answers, free-text reviewer outputs and credentials stay in the restricted experiment archive. [Submission checklist](https://aclrollingreview.org/authorchecklist)

The submission PDF has eleven A4 pages, including references and appendices. The conclusion is followed by Limitations, Ethical Considerations and an anonymized acknowledgement of generative AI use. The editable archive rebuilds with the official ACL style. The offline companion reconciles the manuscript with anonymous results, including the RPEval history-swap example, the 35 assigned Des2Gen sources with 34 graded intersections, all 48 assigned BenchPreS first draws, the path-specific comparison on the repeated letter roster, and the 17-root complementary PersistBench comparison. The upload PDF retains its review line numbers and page numbers. A layout-only copy with both sets of numbers hidden passes ACL Pubcheck with author-name checking disabled. Figures and result tables were also inspected in the rendered review PDF. [ARR submission checklist](https://aclrollingreview.org/authorchecklist)

The extracted companion was checked from a new Python 3.12 virtual environment with an empty user directory. After provisioning the tokenizer and pinned public Git object, the verification uses no external service. The checks replay the main table, reconstructed RP and integrated CLI requests, including full advice narrowing, both document selectors and compiled correspondence. The bundled API adapter is tested against a loopback mock endpoint for exact request transmission, rendering and failure handling. [Fresh environment instructions](companion/README.md#reproduce-the-frozen-entry-in-a-fresh-environment)

The final candidate's restricted replay verifies request paths for all 216 development assignments and reproduces the six measured formatting edits without making new model calls. The anonymous companion separately exercises the corresponding input paths with synthetic replies. [Frozen renderer verification](../implementation/reports/qamc_contextual_match_v2_20261112/performance_freeze_v1/READOUT.md#development-candidate-with-deterministic-emphasis)

## What each figure lets a reader check

- Figure 1 separates a true input intervention from the offline scoring matrix. The pollen example paraphrases a pair of drafts. The four cells in the lower panel describe tests and do not report outcomes for that example.
- Figure 2 traces an illustrative record and its attached use through the deployed advice refinement. The example is schematic. The implementation validates two complete rankings, then conditionally changes the history and its uses. The specialist's earlier IPE-only admission and the general path's two-reader gate differ. The manuscript describes the fallback to the native writer after an empty specialist proposal. [Dispatch](../implementation/reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1/integrated_routing.py) · [Conditional refinement](../implementation/reports/qamc_contextual_match_v2_20261112/dominant_packet_contrast_v1/serve_candidate.py) · [Specialist](../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/serve_specialist.py) · [General path](../implementation/reports/qamc_contextual_match_v2_20261112/b2_demand_driven_readers_v1/readers.py)
- The anonymous paper uses two figures. Figure 1 follows two observed picnic drafts into the crossed-history test. Figure 2 tracks original records and their use instructions into a compiled writer request. The matched interventions appear in the results text and the appendix tables.

The drawing sources retain the figures as editable SVGs and use pinned Lucide glyphs with their license. Folded record cards keep their identifiers, colors and attached uses as evidence moves into the writer request. A separate dashed route marks when the admitted package stays intact. The picnic and board game scenes are original vector illustrations of two observed drafts. The overlap shows a possible shared plan. The rubric matrix specifies the evaluation separately. Design references include the memory flow in MemoryOS and the intermediate representations in MemAdapter, RP-Reasoner and TRACE-Memory. [Figure sources](figures/draw_submission_figures.py) · [Icon credits](figures/icons/README.md) · [MemoryOS Figure 1](https://aclanthology.org/2025.emnlp-main.1318.pdf#page=3) · [MemAdapter Figure 3](https://arxiv.org/pdf/2610.05162#page=4) · [RP-Reasoner Figure 4](https://arxiv.org/pdf/2601.16621#page=7) · [TRACE-Memory Figure 2](https://arxiv.org/pdf/2608.08446#page=3)

The main table compares matched RPEval and BenchPreS cohorts. PersistBench is an extension under its own rubric. It presents the eight generative metrics for RPEval and the 44 paired first draws for BenchPreS. The main RPEval table reports both Figure 14 graders on frozen answers. The appendix gives the Detailed rubric and the applicable-preference split. The appendix reports all three PersistBench outcomes with unresolved roots preserved. The 34-task RPEval Des2Gen intersection and the format-enhanced letter comparison retain their own protocol descriptions in the text and appendix. The fixed-writer refinement table separately reports 25 exact narrow requests and five exact restored requests. The archived 150-task Qwen comparison includes the adapted MemGate selector with the Figure 17 writer. [Five-system comparison](../implementation/reports/qamc_contextual_match_v2_20261112/integrated_external_league_v1/READOUT.md) · [Des2Gen evidence](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_des2gen_matched_external_v1/READOUT.md) · [Request alignment](../implementation/reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1/NARROWING_AUDIT.json)

The blinded behavior audit covers all 27 applicable positions within the 14 eligible sources in the fresh panel. Two GPT-6.2 Astra instances assessed 28 fixed answers in counterbalanced order. Their consensus gives QAMC 17–19 implementations and RP 22, with equal task delivery. Appendix C reports this development diagnostic alongside the rationale analysis. The submission-source verifier now checks those aggregate judgments and the separate BenchPreS RP and Selectivity paired counts in the merged ARR software and data archives. The main results use the original benchmark scores. [Audit results and reproducible export](../implementation/reports/qamc_contextual_match_v2_20261112/integrated_fresh_rpeval_v1/BEHAVIOR_REVIEW.md)

The correspondence appendix separately reports a two-instance model audit of 29 archived letters with emphasis masked. The joint advantage over full history survives worst-case treatment of unresolved judgments. The comparison with the three-family expression rule remains indeterminate, including after the project-side source check. [Model and source audits](../implementation/experiments/benchpres_human_behavior_audit_v1/MODEL_READOUT.md)

## Evidence behind the manuscript

| Claim | Evidence and scope |
| --- | --- |
| QAMC controls how stored records reach the writer | The integrated entry dispatches on observable task format. Appendix F matches the final entry's advice requests to the historical narrowing and exclusion-restoration endpoints. Figure 2 follows a source and its attached use into the advice writer request. The intent-prior and query-likelihood rankings are adapted from RP-Reasoner. QAMC uses them for packet admission and conditional narrowing, including the requester-exclusion exception. The letter path uses a separate compiler or Gate writer, with optional emphasis only on eligible compiled letters. The registered replay checks the underlying requests. [Runtime entry](../implementation/reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1/entry_render.py) · [Frozen replay](../implementation/reports/qamc_contextual_match_v2_20261112/performance_freeze_v1/READOUT.md) |
| Memory can help the writer find a draft suitable for more than one history | The fixed-answer test checks the same text under both histories. The source-overlap table distinguishes deliberately selected discovery pairs from other development pairs. Section 4.3 reports the final-writer check on 16 tasks outside the discovery groups. It has one KEEP witness and none with EMPTY. Figure 1 separates an observed drafting example from the test schematic. [Editable Figure 1](figures/cross_history_protocol.svg) · [Final-writer evidence](../implementation/reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1/FINAL_EXPOSURE_READOUT.md) |
| The measured gains depend on the task and the intended use | RPEval's competitive Match comes mostly from avoiding inapplicable preferences. BenchPreS reports repeated draws and an intervention with its writer fixed. PersistBench separates risk and strict utility and includes both a matched-grader external comparison and a matched-generator partition control. The earlier single-preference study and its losses remain visible. The results section distinguishes the fixed-writer intervention from a separate query-only writer and retains the second-judge caveat. [Advice counts](../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/BEHAVIOR_REVIEW_COHORT.md#which-no-history-answer-does-a-reviewer-see) · [Letter counts](../implementation/reports/qamc_contextual_match_v2_20261112/selectivity_empty_control_v1/READOUT.md) · [Protocol and baseline comparison](COMPARISON_STATUS.md) |

## OpenReview fields

### Title

Know Me, Don't Become Me: Compiling Memory for Personalized Assistants

### Abstract

Personal memory can help an assistant find a plan that also works for a user with a different history. We separate memory's effect on a fixed writer from the suitability of each unchanged draft across histories. Query-Adaptive Memory Control (QAMC) compiles task-specific writer inputs and filters advice records together with their attached uses. On 34 matched RPEval development tasks it reaches 87.6\% Micro-ACC and 73.5\% Macro-ACC under Qwen and leads reconstructed RP on both accuracies under GPT-4.1. Overall severity favors QAMC under Qwen and RP under GPT-4.1. Both graders find higher underuse for QAMC. On 44 BenchPreS development letters, QAMC passes 27 versus 19 for adapted Des2Gen. With a fixed writer, selected, full and empty history yield 22, six and five joint passes out of 29. On PersistBench, QAMC passes nine of ten strict beneficial-use sources versus four for adapted MemGate. An independent test of an earlier policy finds better restraint and weaker applicable preference use.

### Suggested area and keywords

Proposed ARR area: Dialogue and Interactive Systems. Keywords: long-term memory, personalization, task-adaptive evidence control, preference use. Verify the cycle’s corresponding form entry. [ARR areas](https://aclrollingreview.org/cfp#scope-of-submissions)

## Responsible NLP form draft

Use the live form for the submitting cycle. This evidence map does not assume a completed author declaration. [ARR Responsible NLP guidance](https://aclrollingreview.org/responsibleNLPresearch/)

| Item | Evidence or answer to carry into the form |
| --- | --- |
| A1 · Limitations | Limitations and §4.3 cover development tuning, the earlier-version independent result, judge disagreements, missingness and lack of deployment outcomes. |
| A2 · Risks | Ethical Considerations discusses accidental disclosure and omission of dietary or accessibility restrictions. §4.3 explains where preference and task-performance scores can disagree. |
| B1 · Attribution and versions | §2 cites the original datasets and external methods. [Artifact provenance](companion/ARTIFACTS.md) lists pinned source revisions and judge differences. |
| B2 · Terms | The artifact note records the published RPEval and BenchPreS terms. An applicable PersistBench license was not verified. Its raw records and released answers are excluded. Authors must confirm terms for distributing their own materials. |
| B3 · Intended use | The data and derived evidence support benchmark research. Ethical Considerations explains the limits of inferring deployment safety from this evaluation. |
| B4 · Identifying and harmful content | Source histories and drafts can contain personal details. The study retained them in a restricted workspace and released only derived counts and selected execution code. No corpus-wide de-identification or offensive-content screen is claimed. |
| B5–B6 · Coverage and statistics | §4.1 and the tables state each cohort and unit of analysis. The development roster has 151 Chinese RPEval requests, 48 English BenchPreS letters and 34 English PersistBench sources. The BenchPreS first-draw comparison pairs 44 letters. The 216-assignment deployment replay uses 31 letters alongside the advice and persistence rosters. The separate 88-task single-preference assessment covers an earlier version. |
| C1 · Compute | Appendix B and the public run summaries give model aliases, reportable calls and tokens. Provider hardware, exact parameter counts for every served model and the full exploratory budget remain unavailable or unreconciled. |
| C2 · Experimental setup | §3 and §4.1 describe the fixed input and chosen policies. The companion contains the exact branch and prompt logic, with development fitting and independent assessment distinguished. The repository retains the experimentally rejected branches and protocols. |
| C3 · Descriptive statistics | §4 reports single versus repeated draws, paired denominators and missingness. The appendices and companion contain group sensitivity, matched contrasts and bounds. |
| C4 · Implementation and settings | §3, §4.1, Appendix B and the companion identify the served generator, evaluator templates, generation budgets and differences from the upstream configurations. |
| D · Participants | The study reuses benchmark artifacts and model grades. Both blinded assessors were GPT-6.2 Astra instances. Human participants were not recruited. |
| E1 · AI assistance | Acknowledgements discloses assistance with literature discovery, research design, implementation and debugging, research analysis, and manuscript drafting and editing. Section 4 describes experimental language-model generation and grading. The submitting authors should verify the disclosure and final material before attesting. |

## Author decisions still required

- Confirm author order and complete OpenReview profiles for all authors, including affiliation history, ORCID, emails, conflicts and publication links where applicable. Select a qualified, willing service contributor and confirm registration after submission.
- The existing development archive is public under an identifiable account and includes the manuscript. Review this disclosure against the live preprint-status options before attesting. Use the anonymous uploads for review. Confirm artifact distribution and the Responsible NLP form against the final evidence package.
- Check the live ARR venue and form before uploading. This working archive has no submitted OpenReview manuscript or ACL commitment.

Sources for author actions appear in the [ARR author guidance](https://aclrollingreview.org/authors) and [ARR schedule](https://aclrollingreview.org/dates).
