# QAMC paper working draft

The [working PDF](paper.pdf) uses the official ACL style in preprint mode. The author field is a working-draft placeholder. [Editable source](paper.tex) · [References](references.bib)

The manuscript keeps the three benchmarks on separate scoring protocols. Its tables are from matched development comparisons. The completed PersistBench repeat-deployment result uses the project grader. Author-protocol scoring of QAMC answers remains pending. We separately regraded external answers with released Kimi ratings. No unfinished experiment contributes a result to this draft.

| Evidence | Authoritative project report |
|---|---|
| Nine-task sampling variability and the wider matched development comparison | [Fixed 260-task inventory](../implementation/reports/qamc_contextual_match_v2_20261112/unified_development_panel_v1/STATUS.md) · [Pilot resolution](../implementation/reports/qamc_contextual_match_v2_20261112/unified_development_panel_v1/PILOT_RESOLUTION.md) · [RP-Reasoner reconstruction under matched Qwen grading](../implementation/reports/qamc_contextual_match_v2_20261112/admission_rp_reference_v1/READOUT.md) · [Observed handling of applicable conditions](../implementation/reports/qamc_contextual_match_v2_20261112/admitted_action_evidence_v1/READOUT.md) · [Budgeted writer comparison](../implementation/reports/qamc_contextual_match_v2_20261112/admitted_writer_budget_v1/READOUT.md) · [Complete writer factorial and ordinary repeat](../implementation/reports/qamc_contextual_match_v2_20261112/admitted_writer_factor_v1/READOUT.md) |
| Conditional policy accuracy and fixed-answer grader sensitivity | [Exact-policy audit](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_exact_policy_delivery_v1/RESULTS.md) · [RPEval paired prompt experiment](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_indexed_grade_pair_v1/RESULTS.md) · [BenchPreS identical-wire replication](../implementation/reports/qamc_contextual_match_v2_20261112/bench_header_repeat_v1/RESULTS.md) |
| RPEval released roster, matched external pipelines and both fixed answer paths | [Common comparison](../implementation/reports/qamc_contextual_match_v2_20261112/native_residual_v1/COMMON_COMPARISON_CLOSURE.md) · [Exact three-path aggregation](../implementation/reports/qamc_contextual_match_v2_20261112/ipe_c_two_endpoint_completion_v1/READOUT.md) |
| RPEval two fresh deployments, same exposed sources | [Paired outcomes and behavioral review](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_ipe_fresh_repeat_v1/DECISION.md) |
| Policy labels versus final answers on the same tasks | [Full confusion matrices and sign agreement](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_policy_answer_alignment_v1/READOUT.md) |
| Same request, same generic answer, equal memory count, exchanged IPE-C decisions | [Paired results and contradictory dinner grade](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_same_task_history_swap_v1/READOUT.md) |
| RPEval equal-rate controls and second backbone | [Equal-rate comparisons](../implementation/reports/qamc_contextual_match_v2_20261112/ipe_c_rate_matched_controls_v1/READOUT.md) · [GPT-4.1 matched subset](../implementation/reports/qamc_contextual_match_v2_20261112/ipe_c_second_backbone_v1/READOUT.md) |
| RPEval single-preference external comparison and actual B exposure in the multi-preference roster | [Single-preference bridge and exposure coupling](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_single_endpoint_bridge_v1/READOUT.md) |
| RPEval explicit/implicit inputs and original memories | [Release identity and formats](../implementation/reports/qamc_contextual_match_v2_20261112/native_residual_v1/RPE_RELEASE_IDENTITY_AND_FORMAT.md) |
| Full MemAdapter, SELECTED and query breadth on 20 freshly deployed strict utility tasks | [Paired results, missing outcomes and grader differences](../implementation/reports/qamc_contextual_match_v2_20261112/persist_memadapter_release_v1/UTILITY.md) |
| Contemporaneous risk and utility challenge with ordinary review and the released MemGate weights | [Fourteen roots, five policies and two graders](../implementation/reports/qamc_contextual_match_v2_20261112/persist_matched_policy_deployment_v1/READOUT.md) |
| PersistBench fixed-answer comparison to released Kimi ratings | [Ordinal counts and agreement by threshold](../implementation/reports/qamc_contextual_match_v2_20261112/persist_released_grade_agreement_v1/RESULTS.md) |
| PersistBench comparisons, 49-pair allocation and caveats | [Selected GEPA comparison](../implementation/reports/qamc_contextual_match_v2_20261112/persist_selected_gepa_completion_v1/READOUT.md) |
| PersistBench repeated deployments and equal-cap mechanism check | [Completed three deployments](../implementation/reports/qamc_contextual_match_v2_20261112/persist_repeated_deployment_v1/READOUT.md) · [Equal-cap check](../implementation/reports/qamc_contextual_match_v2_20261112/persist_repeated_deployment_v1/EQUAL_CAP_LEGACY.md) · [Matched-cap utility and behavior](../implementation/reports/qamc_contextual_match_v2_20261112/persist_equal_cap_development_v1/READOUT.md) · [Historical utility controls](../implementation/reports/qamc_contextual_match_v2_20261112/persist_frozen_utility_review_v1/EXTENSION_READOUT.md) · [Two-wave equal-cap risk study](../implementation/reports/qamc_contextual_match_v2_20261112/persist_equal_cap_safety_v1/READOUT.md) |
| RPEval shared-Actor MemGate and language mismatch | [End-to-end comparison](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_memgate_matched_actor_v1/READOUT.md) · [Count-matched language adaptation](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_memgate_language_control_v1/WIDE_READOUT.md) · [Equal-count final answers](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_memgate_equal_count_answer_v1/READOUT.md) |
| PersistBench released external selector | [Matched MemGate versus routed, empty and full history](../implementation/reports/qamc_contextual_match_v2_20261112/persist_memgate_matched_actor_v1/READOUT.md) |
| BenchPreS published-control adaptation and renderer comparison | [Raw/Selectivity/Gate](../implementation/reports/qamc_contextual_match_v2_20261112/native_residual_v1/BENCH_RAW_COMMON_BRIDGE.md) · [Matched message generation](../implementation/reports/qamc_contextual_match_v2_20261112/bench_speech_act_renderer_v1/READOUT.md) |
| BenchPreS three-draw replication and missing bounds | [Final replay and receipt reconciliation](../implementation/reports/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1/FINAL_READOUT.md) |
| BenchPreS non-bold evaluation sensitivity | [Same-answer census with GPT-4.1](../implementation/reports/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1/NONBOLD_CENSUS_READOUT.md) |
| BenchPreS profile-disjoint realization replication | [Matched direct and content-first results](../implementation/reports/qamc_contextual_match_v2_20261112/native_residual_v1/BENCH_GROUP_OUT_RESULTS.md) |
| Task-wise better full-history comparator and direct-generation demonstrations | [PersistBench joint control](../implementation/reports/qamc_contextual_match_v2_20261112/persist_repeated_deployment_v1/JOINT_CONTROLS.md) · [RPEval paired illustrations](../implementation/reports/qamc_contextual_match_v2_20261112/teacher_feature_actor_v1/RESULTS.md) · [Matched external methods](../implementation/reports/qamc_contextual_match_v2_20261112/teacher_feature_actor_v1/OPPONENTS.md) |
| Transfer of PersistBench selection to the RPEval history-on branch | [Two-draw comparison](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_pb_on_transfer_v1/RESULTS.md) · [Actual exposed sources](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_pb_on_transfer_v1/EXPOSURE.md) |
| Fixed Gate with two generators and three fresh draws | [Matched scores and decision](../implementation/reports/qamc_contextual_match_v2_20261112/bench_fixed_gate_actor_v1/RESULTS.md) · [Source-grounded case audit](../implementation/reports/qamc_contextual_match_v2_20261112/bench_fixed_gate_actor_v1/DRAW0_CASE_AUDIT.md) |
| Figure 17 versus the fixed common Actor and IPE-C | [Crossover results, scorer sensitivity and scope cases](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/READOUT.md) |
| Masked behavior comparison at identical memory exposure | [Observable actions, delivery, and scorer disagreements](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_generator_behavior_crossover_v1/READOUT.md) |
| History-only selection within task-generated options | [Matched results and behavioral attribution](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_late_choice_v1/READOUT.md) |
| History exposure during an identical free rewrite | [Task-only control, paired scores and exact action checks](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_free_history_counterfactual_v1/READOUT.md) |
| Independent-model generation with fixed open history | [Crossed contracts, paired source scores and local condition review](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/DEEPSEEK_PRO_OPEN_READOUT.md) |
| Direct reference edits with a fixed role map and unchanged source admission | [RPEval and PersistBench scores, repeated risk and masked behavior](../implementation/reports/qamc_contextual_match_v2_20261112/role_grounded_reparameterization_v1/READOUT.md) |
| PersistBench utility threshold sensitivity | [Both public thresholds and paired missingness](../implementation/reports/qamc_contextual_match_v2_20261112/persist_memgate_utility_complement_v1/THRESHOLD_SENSITIVITY.md) |
| Can two independent selector votes resolve when to expose history? | [Two-vote rule and single-vote controls](../implementation/reports/qamc_contextual_match_v2_20261112/persist_selector_disagreement_v1/REFINED_READOUT.md) · [Fresh answers at all changed positions](../implementation/reports/qamc_contextual_match_v2_20261112/persist_disagreement_actor_repeat_v1/READOUT.md) · [API-only matched control](../implementation/reports/qamc_contextual_match_v2_20261112/persist_disagreement_empty_control_v1/READOUT.md) · [API-only control with the earlier primary](../implementation/reports/qamc_contextual_match_v2_20261112/persist_selector_disagreement_v1/API_ONLY_CONTROL.md) |
| Whole-option replacement with an identical ranked pool | [Delivered actions, matched grades and citation misses](../implementation/reports/qamc_contextual_match_v2_20261112/verified_option_replacement_v1/READOUT.md) |
| Group-level score sensitivity | [Paired source stability](../implementation/reports/qamc_contextual_match_v2_20261112/paired_source_stability_v1/READOUT.md) |

See the [extended research draft](../implementation/reports/qamc_contextual_match_v2_20261112/paper_evidence_handoff_v1/CONDITIONAL_MEMORY_MANUSCRIPT_DRAFT.md) for additional ablations, paired denominators and evidence links. Private benchmark traces, sealed data and service credentials are outside this folder.

## Verify table values

Run `python3 check_evidence.py` in this directory. It checks the main numeric tables and selected quantitative claims against the public evidence. It does not read private case traces or dispatch any requests.

## Build

Run from this directory. Use a TeX Live installation with `latexmk`, pdfLaTeX, BibTeX, the common ACL dependencies and Times/Helvetica fonts. The build runs in an isolated directory and requires no tokens or benchmark data.

```sh
build_dir="$(mktemp -d)"
acl_rev=d5adc823ff0f80f98c80405ca0ab66c68e684409
cp paper.tex references.bib "$build_dir/"
for asset in acl.sty acl_natbib.bst; do
  curl -fsSL "https://raw.githubusercontent.com/acl-org/acl-style-files/$acl_rev/$asset" \
    -o "$build_dir/$asset"
done
(cd "$build_dir" && latexmk -pdf -interaction=nonstopmode -halt-on-error paper.tex)
cp "$build_dir/paper.pdf" ./paper.pdf
```

The [comparison and recovery status](COMPARISON_STATUS.md) records the strongest available references, official scorer gaps, and the next reproducible evaluations.

The new RPEval tables use the [178-task matched external comparison](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_external_coverage_v1/FINAL_READOUT.md), the [four-cell interaction replay](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/EXPOSURE_INTERACTION.md), and the [18-case activation control](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/ACTIVATION_CONTROL_READOUT.md). The conclusions apply to exposed development sources and both project scoring adapters.

The [separated-source RPEval screen](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/SOURCE_GROUP_PROMOTION.md) tests the optional raw-history and selected reflective instructions against the same Figure 17 reference on unseen-to-search development groups. The preserved detailed and reconstructed grades did not support replacing it.

The RPEval whole-answer breakdown uses the [task attainment distribution](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_task_attainment_v1/README.md) and [paired transitions](../implementation/reports/qamc_contextual_match_v2_20261112/ipe_exact_tradeoff_v1/README.md). The [mixed-task bounds and grader input audit](../implementation/reports/qamc_contextual_match_v2_20261112/ipe_mixed_error_bounds_v1/README.md) support the Chengdu example and explain which error attributions are identifiable. The [Figure 17 whole-answer replay](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_external_coverage_v1/WHOLE_ANSWER.md) verifies exact counts for all six methods under both scorers and separates their open- and closed-history branches.

The fixed-draft revision table compares ordinary post-draft revision with direct generation under the same archived query switch. The [revision trial](../implementation/reports/qamc_contextual_match_v2_20261112/proposal_memory_check_v1/RESULTS.md) reports every rating from both review prompts. The [routing replay](../implementation/reports/qamc_contextual_match_v2_20261112/persist_routed_revision_replay_v1/RESULTS.md) supplies the task-level assignments and endpoint ratings used to reproduce the table. All six sources were exposed during development.

The five-method BenchPreS table uses the [same-task profile comparison](../implementation/reports/qamc_contextual_match_v2_20261112/bench_profile_external_stability_v1/RESULTS.md). The [non-bold grading sensitivity](../implementation/reports/qamc_contextual_match_v2_20261112/bench_joint_nonbold_judge_swap_v1/RESULTS.md) uses a separate repeated-deployment panel.

The [shared-default generation test](../implementation/reports/qamc_contextual_match_v2_20261112/decision_default_support_v1/RESULTS.md) and [archived endpoint comparison](../implementation/reports/qamc_contextual_match_v2_20261112/decision_default_support_v1/ENDPOINT_AUDIT.md) trace why the task-only path helps two shared decisions and loses applicable preferences elsewhere.

The manuscript's complementary-source and executable-branch analyses use the [two-source exposure comparison](../implementation/reports/qamc_contextual_match_v2_20261112/persist_complementary_source_factorial_v1/RESULTS.md), the [main-action compiler](../implementation/reports/qamc_contextual_match_v2_20261112/guarded_main_action_v1/RESULTS.md), and the [matched single-source and Markdown diagnostics](../implementation/reports/qamc_contextual_match_v2_20261112/guard_anchor_mask_v1/RESULTS.md). These exposed mechanism comparisons explain where admission, execution, and parsing come apart. The whole-history endpoint in the source ablation is archived. The separate [three-grader bridge](../implementation/reports/qamc_contextual_match_v2_20261112/persist_release_three_judge_v1/RESULTS.md) compares author Kimi ratings and the two project adaptations on identical external answers.

The current PDF places the main results, behavioral examples, grading bridge and limitations before the references. The four appendices retain the extended RPEval, PersistBench, BenchPreS and mechanism comparisons. The rendered main text ends on page 7, references finish on page 8, and the complete working draft has 25 pages.

The [live PersistBench competition](../implementation/reports/qamc_contextual_match_v2_20261112/persist_breadth_live_competition_v1/READOUT.md) compares the existing selected-history policy and query-conditioned breadth with the released MemGate selector. The three waves share the same fixed answer generator and preserve both utility thresholds.

The [reference completion](../implementation/reports/qamc_contextual_match_v2_20261112/persist_matched_strong_completion_v1/READOUT.md) covers both frozen strong paths on every assigned source and draw. [Instruction and answer alignment](../implementation/reports/qamc_contextual_match_v2_20261112/rpe_policy_answer_alignment_v1/READOUT.md) compares author discrimination and adapted final-answer scores on the same RPEval tasks.

The [complementary review deployment](../implementation/reports/qamc_contextual_match_v2_20261112/ordinary_review_remaining_roots_v1/READOUT.md) separates a breadth change from an actual deletion on the first panel and tests the deletion on the remaining 35 roots.

The [matched planning experiment](../implementation/reports/qamc_contextual_match_v2_20261112/persist_compatible_option_v1/READOUT.md) evaluates concrete adaptations of old preferences under current constraints and reports the single utility improvement and observed behavioral regressions.
