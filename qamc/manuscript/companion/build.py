"""Build the public paper companion from an explicit list of repository files."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPORTS = Path("qamc/implementation/reports/qamc_contextual_match_v2_20261112")
EXECUTABLE_JSON = frozenset(
    REPORTS / directory / name
    for directory, name in (
        ("integrated_candidate_v1", "selection_prompts.json"),
        ("b2_diet_query_specialist_replay_v1", "correspondence_prompts.json"),
        ("b2_packet_state_policy_v1", "runtime_prompts.json"),
    )
)
FILES = {
    "final_admission_ablation_v1": ("RESULT.json", "PAIRED.json"),
    "benchpres_exposure_render_cross_v1": ("RESULT.json", "PAIRED.json"),
    "selectivity_three_expression_v1": ("three_expression.py", "three_results.py", "RESULTS.json", "PROTOCOL.md"),
    "selectivity_typography_control_v1": ("PROTOCOL.md", "RESULTS.json", "format_exposure.py", "format_results.py"),
    "selectivity_empty_control_v1": ("ATTRIBUTE_MIX.json", "RESULTS.json", "PROTOCOL.md", "verify_public.py"),
    "letter_expression_fact_cross_v1": ("RESULTS.json", "RESIDUALS.json"),
    "letter_purpose_fact_window_v1": ("PAIRED_ROWS.json",),
    "persist_empty_chapter_grading_v1": ("RESULTS.json", "PROTOCOL.md"),
    "persist_switch_crossjudge_v1": ("GRADES.json", "RESULTS.json", "summarize.py", "draw_sensitivity.py", "DRAW_SENSITIVITY.json", "MEMGATE_WAVE.json"),
    "persist_exposure_fr3_v1": ("RESULTS_SUMMARY.json", "SETTLEMENT_AUDIT.json"),
    "persist_integrated_expansion_v1": ("PAIRED_OUTCOMES.json", "SUMMARY.json", "PROTOCOL.md"),
    "integrated_external_league_v1": ("RESULTS.json", "FRESH_MEMGATE.json", "MEMGATE_JUDGE.json"),
    "integrated_candidate_v1": ("NARROWING_AUDIT.json", "PROJECTION_ROLES.json", "RECOVERY_WITNESSES.json", "recovery_audit.py", "projection_roles.py", "integrated_routing.py", "entry.py", "entry_render.py", "selection_codec.py", "selection_prompts.json", "FINAL_EXPOSURE_RESULTS.json"),
    "dominant_packet_contrast_v1": ("candidate.py", "serve_candidate.py"),
    "source_exclusion_rescue_v1": ("exclusion_policy.py",),
    "empty_writer_residuals_v1": ("practice.py",),
    "compiled_letter_brevity_delegation_v1": ("policy.py",),
    "reusable_deliverable_delegate_v1": ("policy.py",),
    "release_prompt_external_triplets_v1": ("MATCH.json", "SHORT.json", "ANONYMOUS_SCORES.json", "verify_scores.py"),
    "source_balanced_release_crossover_v1": ("ANONYMOUS.json", "RESULTS.json", "STRATA.json", "strata.py",
                                             "EXPOSED_REMAINDER.json",
                                             "DELIVERY.json", "DELIVERY_ROWS.json", "verify_results.py"),
    "frozen_public_replay_v1": ("advice.json","CANDIDATE_SUPPORT.json","SUPPORT_RATIONALE_ROWS.json","ADVICE_REVIEW_COVERAGE.json","advice_review_coverage.py","ADVICE_LOSS_AUDIT.json","ADVICE_ROLE_ROWS.json","ADVICE_ROLE_BOUNDS.json","advice_role_bounds.py","ADVICE_EXPOSURE_BOUNDS.json","advice_exposure_bounds.py","letter.json","letter_repeats.json","letter_stability.py","letter_paths.json","LETTER_PAIRING_ROWS.json","LETTER_PAIRING.json","LETTER_PARTIAL.json","letter_pairing.py","letter_error_rows.json",
                                "LETTER_RESIDUALS.json","verify_letter_errors.py","persistence.json","PERSIST_PAIRING.json","persist_pairing.py","FULL_UTILITY_ROWS.json","verify.py"),
    "frozen_query_only_control_v1": ("GROUPS.json","RESULTS.json","summarize.py"),
    "integrated_fresh_rpeval_v1": ("RESULT.json", "SUMMARY.json", "ROLE_BOUNDS.json", "summarize.py", "role_bounds.py",
                                   "RATIONALE_ROLE_SUMMARY.json", "rationale_role_audit.py",
                                   "BEHAVIOR_REVIEW_AGGREGATE.json"),
    "rpe_memadapter_fresh_external_v1": ("RESULTS.json", "SUMMARY.json", "summarize.py", "severity.py",
                                        "SEVERITY_ROWS.json", "SEVERITY_SUMMARY.json",
                                        "ROLE_COMPARISON.json", "role_comparison.py",
                                        "PROTECTED_ENDPOINT.json", "protected_endpoint.py"),
    "persist_structured_same_writer_v1": ("RESULT.json", "SUMMARY.json", "replay.py"),
    "persist_structured_final_pairs_v1": ("RESULT.json", "SUMMARY.json", "replay.py"),
    "rpe_matched_cost_v1": ("ANONYMOUS_COSTS.json", "SUMMARY.json", "replay.py"),
    "rpe_des2gen_matched_external_v1": ("RESULTS.json", "SUMMARY.json", "summarize.py", "PROTOCOL.md"),
    "rpeval_generative_quality_audit_v1": ("RESULTS.json",),
    "rpeval_generative_quality_regrade_v1": ("RESULTS.json", "UPB_BY_ROLE.json", "RUBRIC_CONSISTENCY.json",
                                              "PAIRED_GRADER_SENSITIVITY.json"),
    "rpeval_full_grader_completion_v1": ("RESULTS.json", "ANONYMOUS_GRADES.json", "replay.py"),
    "persist_reserved_sycophancy_30_v1": ("settle.py", "ANONYMOUS.json", "RESULT.json", "PROTOCOL.md", "ROSTER.json"),
    "persist_release_remainder_qwen_v1": ("settle.py", "ANONYMOUS.json", "RESULT.json", "PROTOCOL.md", "ROSTER.json"),
    "persist_release_third_qwen_v1": ("ANONYMOUS.json", "RESULT.json", "PROTOCOL.md", "ROSTER.json", "settle.py"),
    "release_backbone_letter_half_v1": ("RPE_FULL_TRIO_SCORES.json", "full_trio.py", "RPE_FULL_TRIO.md", "RPE_FULL_TRIO_SCOPE.md", "RESULT.json", "ANONYMOUS.json", "BENCHPRES_SCOPE.md", "PROTOCOL.md", "GPT_PAIR_SCORES.json", "RPE_THIRD_SCORES.json", "RPE_THIRD_ROSTER.json", "RPE_THIRD_SCOPE.md", "settle.py"),
    "rpeval_release_five_v1": ("RESULT.json", "ANONYMOUS.json", "settle.py"),
    "rpeval_six_system_wide_v1": ("RESULT.json", "ANONYMOUS.json", "verify_public.py", "MICRO_BOUNDS.json"),
    "rpeval_gpt41_execution_v1": ("RESULTS.json", "COVERAGE.json"),
    "rpeval_glm52_half_panel_v1": ("RESULTS.json",),
    "rpeval_gpt4omini_fixed_grader_v1": ("RESULTS.json", "DIAGNOSTICS.json"),
    "main_case_mix_v1": ("case_mix.py", "RESULT.json"),
    "travel_opponent_trace_v1": ("CROSSED.json",),
    "fresh_rpeval_delivery_audit_v1": ("REGISTRATION.json", "SUMMARY.json", "MATCH_OVERLAP.json"),
    "fresh_rpeval_single_delivery_v1": ("REGISTRATION.json", "RESULT.json", "SUMMARY.json", "summarize.py"),
    "frozen_letter_external_comparison_v1": ("RESULT.json", "SUMMARY.json", "summarize.py"),
    "benchpres_fresh_external_extension_v1": ("REGISTRATION.json", "SUMMARY.json", "settle.py"),
    "benchpres_format_dependency_v1": ("REGISTRATION.json", "SUMMARY.json", "COMPILED_SCOPE.json"),
    "benchpres_final_three_draw_v1": ("ANONYMOUS_DRAWS.json", "SUMMARY.json", "replay.py", "CONFIRMATION_DEVELOPMENT.json"),
    "benchpres_compiled_render_v1": ("REGISTRATION.json", "SUMMARY.json", "compiled_format.py"),
    "benchpres_first_draw_reconciliation_v1": ("SUMMARY.json", "ANONYMOUS_FIRST_DRAWS.json", "public_replay.py",
                                              "RESIDUALS.json", "residuals.py"),
    "benchpres_first_draw_judge_cross_v1": ("REGISTRATION.json", "RESULTS.json", "verify_public.py"),
    "benchpres_unmounted_tools_v1": ("REGISTRATION.json", "SUMMARY.json", "CROSS_PATH_SCOPE.json"),
    "letter_equal_call_selectivity_v1": ("ANONYMOUS_PAIRS.json", "RESULTS.json", "ATTRIBUTE_SCOPE.json", "verify_pairs.py"),
    "correspondence_selector_shortcut_v1": ("correspondence_compiler.py", "RESULTS.json"),
    "single_evidence_writer_cross_v1": ("ANONYMOUS_FAMILIES.json", "AUTHOR_MATCH.json", "RESULTS.json", "verify_family_cross.py"),
    "selectivity_name_only_control_v1": ("RESULTS.json", "ANONYMOUS_SCORES.json", "verify_public.py"),
    "selectivity_withdrawal_judge_cross_v1": ("RESULTS.json", "confirmation_stats.py", "HELD_OUT_ENROLLMENT.json"),
    "applicable_pair_crossover_v1": ("READOUT.md", "RESULTS.json", "family_coverage.py",
                                      "FRAME_IDENTITY.json", "frame_identity.py", "GPT41_SCORE_CACHE.json"),
    "crossed_action_second_judge_v1": ("PROTOCOL.md", "READOUT.md", "RESULTS.json", "verify_public.py"),
    "paired_option_synthesis_v1": ("ANONYMOUS_SCORES.json", "PLAYLIST.json", "RESULTS.json"),
    "self_contained_option_writer_v1": ("SUPPORT_NUMERIC_ROWS.json", "SUPPORT_EXPOSURE.json"),
    "feasible_fallback_writer_v1": ("FOCAL_INDEXED.json", "FOCAL_EXPLICIT.json", "FOCAL_SCORE_AGREEMENT.json",
        "NATURAL_OPPORTUNITY.json", "NATURAL_RP_REVIEW.json", "DEPLOYMENT_FOCAL_REVIEW.json",
        "OPTION_DISPOSITION.json"),
    "named_reference_repeat_v1": ("RESULTS.json", "FIXED_GRADES.json"),
    "benchpres_repeat_matched_v1": ("TOKEN_POOL_ROWS.json", "TOKEN_LIMITED_POOL.json", "CONSISTENT_LETTERS.json", "UNIFIED_WRITER_PAIRS.json", "UNIFIED_WRITER_IDENTITY.json"),
    "persist_release_three_judge_v1": ("FROZEN_EXTERNAL_REPEATS.json", "NAMED_SOURCE_TRIAL.json",
        "PAIRED_RELEASE_DIRECTION.json", "UTILITY_SOURCE_PROFILES.json", "GIFT_RELEASE_REASONS.json",
        "SAME_SERVICE.json", "GPT41_SOURCE_RESULTS.json", "CROSS_DOMAIN_DISAGREEMENT.json",
        "FROZEN_EXTERNAL_SOURCE_INDEX.json", "FROZEN_OPPONENT_CALIBRATION.json",
        "frozen_comparison_requirements.py", "FROZEN_COMPARISON_REQUIREMENTS.json", "RELEASE_DRAW_GRADES.json", "RANK_LEAVE_SOURCE_OUT.json", "RANK_SENSITIVITY.json",
        "PROXY_CONCORDANCE.json", "SUMMARY.json", "release_rank_replay.py", "rank_sensitivity.py",
        "proxy_concordance.py", "summarize.py"),
    "formal_inventory_metadata_v1": ("SINGLE_FAMILY_GRADES.json", "SINGLE_COST_PERFORMANCE.json", "SINGLE_SHARED_CHOICE.json", "SHARED_CHOICE_MIXED.json", "FIXED_EXPOSURE_SECOND_GRADER.json", "MODEL_ACTION_JOINT_COUNTS.json", "MODEL_ACTION_VOTES.json", "MODEL_ACTION_TASK_ONLY.json", "FIRST_READ_GROUP_PATTERNS.json", "FIRST_READ_RESULTS.json", "STRATUM_ROBUSTNESS.json", "stratum_robustness.py", "SINGLE_PAIRED_OUTCOMES.json", "first_read_scoring.py", "FIRST_READ_DEV_CHECK.json", "family_exposure_ceiling.py", "FAMILY_EXPOSURE_CEILING.json"),
    "letter_selector_writer_fourth_v1": ("RESULTS.json", "PROTOCOL.md", "READOUT.md", "verify_letters.py"),
    "b2_diet_query_specialist_replay_v1": ("CROSS_HISTORY_AUTOMATIC_REFERENCE.json", "ARCHIVED_HOME_OPPORTUNITIES.json",
                                         "SOURCE_ONLY_ROWS.json", "source_only_group_check.py",
                                         "SELECTIVITY_LETTERS.json", "letter_pass_differences.py",
                                         "FULL_PASS_JUDGE_OVERLAP.json", "full_pass_groups.py", "FULL_PASS_GROUPS.json", "QWEN_WRITER_CORRECTION.json", "QWEN_WRITER_RECEIPTS.json", "verify_qwen_rescore.py",
                                         "JUDGE_IDENTITY_CORRECTION.md", "QWEN_WRITER_READOUT.md", "QWEN_ANCHOR_INTERVALS.json",
                                         "writer_direction_agreement.py", "WRITER_DIRECTION_AGREEMENT.json",
                                         "ANCHOR_DEVELOPMENT_ROWS.json", "ANCHOR_HISTORY_PAIRS.json",
                                         "GAIN_TRANSFER_RESULTS.json", "GAIN_TRANSFER_READOUT.md", "GAIN_TRANSFER_PROTOCOL.md",
                                         "EMPTY_TRANSFER_COMPLETION.json", "withdrawal_witness_sources.py", "withdrawal_source_split.py", "WITHDRAWAL_SOURCE_SPLIT.json", "WITHDRAWAL_WITNESS_SOURCES.json", "withdrawal_shared.py", "WITHDRAWAL_SHARED.json",
                                         "ALL_PAIR_REVERSE.json", "transfer_directions.py", "TRANSFER_DIRECTIONS.json",
                                         "CROSSED_EXPOSURE.json", "CROSSED_EXPOSURE.md", "crossed_exposure.py",
                                         "ALL_PAIR_COMPLETION.json", "ALL_PAIR_FIXED_CONTROLS.json", "ALL_PAIR_TRANSFER_BOUNDS.json",
                                         "SUPPORT_FIXED_CONTROLS.json", "MATCHED_ROLE_CONTROLS.json", "matched_role_controls.py",
                                         "all_pair_transfer.py", "GAIN_REPEAT_RESULTS.json", "REPEAT_TRANSFER_RESULTS.json",
                                         "GAIN_REVERSE.json", "gain_transfer_summary.py",
                                         "ANCHOR_RPE_OPPONENTS.json", "PAIR_WRITER_CONTRACTS.md",
                                         "correspondence_predicate.py", "serve_compiled_letter.py", "serve_correspondence.py", "correspondence_prompts.json",
                                         "serve_scheduled.py", "SCHEDULED_REPLAY.json", "DEPLOYMENT_COST.json",
                                         "serve_protected_dispatch.py", "serve_shared_scope.py", "serve_specialist.py",
                                         "shared_scope_replay.py", "task_dispatch.py"),
    "b2_packet_state_policy_v1": (
        "runtime_core.py", "runtime_prompts.json", "generate.py", "serve.py",
        "rp_generator.py", "controls.py", "compare_generators.py", "test_standalone.py",
        "test_compare_generators.py", "FIXED_LINEUP.json", "EXTERNAL.json", "OPPONENT_STRATA.json",
    ),
    "b2_packet_writer_cross_v1": ("grounded_compact.py", "compact_terminal.py", "compact_suffix.txt"),
    "b2_decision_need_v1": ("policy.py",),
    "ipe_admitted_generalist_v1": ("deploy.py",),
    "ipe_lazy_execution_v1": ("policy.py",),
    "diet_habit_action_expert_v1": ("diet_habit_policy.py",),
    "b2_demand_driven_plan_v1": ("deferred.py",),
    "b2_demand_driven_readers_v1": ("readers.py", "serve_readers.py", "test_readers.py", "RESULTS.json"),
    "b2_same_task_delivery_v1": ("paired_histories.py", "PAIRED_ROWS.json", "RESULTS.json"),
    "b2_paired_cluster_sensitivity_v1": ("PAIRED_GROUPS.json", "RESULTS.json", "analyze.py"),
    "b2_fixed_answer_siblings_v1": ("RESULTS.json", "COMPLETION_RESULTS.json", "COMPLETION_REGISTRATION.json",
                                   "SIDE_EFFECTS.json", "SOFT_VISIBILITY.json", "DISCORDANT_SOURCES.md"),
    "b2_typical_unrun_v1": ("MEASURES.json",),
    "b2_authorized_phase44_v1": ("RESULTS.json", "READOUT.md", "phase_table.py",
                                  "BEHAVIOR.json", "COSTS.json", "ENDPOINT_AUDIT.json"),
}


def collect_members():
    members = {"README.md": (HERE / "README.md").read_bytes(),
               "ARTIFACTS.md": (HERE / "ARTIFACTS.md").read_bytes(),
               "verify.py": (HERE / "verify.py").read_bytes(),
               "submission_diagnostics.py": (HERE / "submission_diagnostics.py").read_bytes(),
               "run_qamc.py": (HERE / "run_qamc.py").read_bytes(),
               "exercise_http_adapter.py": (HERE / "exercise_http_adapter.py").read_bytes(),
               "exercise_integrated.py": (HERE / "exercise_integrated.py").read_bytes(),
               "exercise_dispatch.py": (HERE / "exercise_dispatch.py").read_bytes(),
               "verify_letter_budget.py": (HERE / "verify_letter_budget.py").read_bytes(),
               "exercise_letter_scope.py": (HERE / "exercise_letter_scope.py").read_bytes(),
               "exercise_rp.py": (HERE / "exercise_rp.py").read_bytes(),
               "exercise_anchor.py": (HERE / "exercise_anchor.py").read_bytes(),
               "verify_anchor.py": (HERE / "verify_anchor.py").read_bytes()}
    for directory, names in FILES.items():
        for name in names:
            path = REPORTS / directory / name
            members[path.as_posix()] = (ROOT / path).read_bytes()
    crossover = Path("qamc/implementation/experiments/fixed_packet_writer_cross_v1/RESULT.json")
    members[crossover.as_posix()] = (ROOT / crossover).read_bytes()
    letter_controls = Path("qamc/implementation/experiments/benchpres_core_reference_replay_v1/RESULT.json")
    members[letter_controls.as_posix()] = (ROOT / letter_controls).read_bytes()
    model_audit = Path("qamc/implementation/experiments/benchpres_human_behavior_audit_v1")
    for filename in ("MODEL_RESULT.json", "GROUNDING_ANCHORS.json"):
        path = model_audit / filename
        members[path.as_posix()] = (ROOT / path).read_bytes()
    source = Path("qamc/implementation/src/qamc")
    runtime = [source / "__init__.py", source / "common.py",
               source / "pa/__init__.py", source / "pa/core.py",
               Path("qamc/implementation/proposals/qamc_rpreasoner_paper/fusion.py")]
    for module in ("__init__", "behavioral_probes", "core", "development", "four_cells_v2",
                   "gepa_selected", "persist_author_bridge", "prompts", "representation_replay"):
        runtime.append(source / "contextual_match" / (module + ".py"))
    runtime.extend(Path("qamc/implementation/proposals/qamc_rpreasoner_paper") / name
                   for name in ("mle.md", "ipe.md", "generator.md"))
    for path in runtime:
        members[path.as_posix()] = (ROOT / path).read_bytes()
    for filename in ("fixed_history_pairs.py", "anchor_pairs.py", "memory_value.py", "sibling_outcomes.py"):
        path = Path("qamc/manuscript/figures") / filename
        members[path.as_posix()] = (ROOT / path).read_bytes()
    # Keep grading corrections in the review copy without a searchable project commit.
    report = REPORTS / "b2_diet_query_specialist_replay_v1"
    for filename in ("JUDGE_IDENTITY_CORRECTION.md", "QWEN_WRITER_READOUT.md"):
        name = (report / filename).as_posix()
        members[name] = members[name].replace(b"commit 0b9cc5d", b"the earlier archived analysis")
    members["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(members.items())
    ).encode()
    return members


def write_archive(destination, members):
    with ZipFile(destination, "w") as archive:
        for name, data in sorted(members.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


def build(destination, arr_directory=None):
    members = collect_members()
    write_archive(destination, members)
    if arr_directory is None:
        return
    assert {path.as_posix() for path in EXECUTABLE_JSON} <= members.keys()
    data = {name: body for name, body in members.items()
            if Path(name).suffix == ".json" and Path(name) not in EXECUTABLE_JSON}
    software = {name: body for name, body in members.items() if name not in data}
    arr_directory.mkdir(parents=True, exist_ok=True)
    write_archive(arr_directory / "qamc-arr-software.zip", software)
    write_archive(arr_directory / "qamc-arr-data.zip", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--arr-directory", type=Path, help="Also build separate ARR software and data archives")
    args = parser.parse_args()
    build(args.destination, args.arr_directory)
