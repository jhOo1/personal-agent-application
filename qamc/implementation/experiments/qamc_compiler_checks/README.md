# Source-linked withdrawal in QAMC

Run from `qamc/implementation` with Python 3.11. Both scripts use only local files and the standard library. Leave assertions enabled.

```sh
python -X utf8 -B experiments/qamc_compiler_checks/check.py
python -X utf8 -B experiments/qamc_compiler_checks/margins.py
```

## Writer input

`check.py` calls the repository's `integrated_candidate_v1/entry_render.py` with synthetic replies. Only the transport size check uses a local UTF-8 byte bound in place of tokenizer counts. The code under `reports/qamc_contextual_match_v2_20261112/` handles routing, ranking validation, assembly, source selection and construction of the final writer input.

Three records give eight possible Drive sets per reader and eight patterns of explicit exclusions. Of 512 synthetic inputs, 64 close at the prior. On the remaining 448, empty and full intersections preserve 152 and 8 packets respectively. Of 288 strict nonempty intersections, 144 narrow directly, 96 restore some disputed sources and still narrow, and 48 restore all omitted sources. These counts describe the test design. They do not estimate usage frequencies.

The checks compare each channel's original order, the complete retained records, their assigned uses, the task and the task-only plan. Reapplying the same rank maps to the resulting structured packet leaves it unchanged. The tests cover invalid required ranks, invalid optional refinement, native fallback and bypass of an unnecessary second reader. A retained free-text instruction can still mention the topic of a withdrawn source.

Read `b2_packet_state_policy_v1/runtime_core.py` for assembly, `b2_diet_query_specialist_replay_v1/serve_specialist.py` for required readers, `dominant_packet_contrast_v1/serve_candidate.py` for optional refinement, and `source_exclusion_rescue_v1/exclusion_policy.py` and `dominant_packet_contrast_v1/candidate.py` for source selection and restriction.

## Anonymous profile traces

`margins.py` joins the 80 records in `manuscript/revisions/v4.12/projection_trace.json` and `prior_full.json` by question ID and profile role. The trace exporter is `experiments/profile_switch_v1/projected.py`. The 20 recorded refinement calls include 7 empty intersections and 13 reductions across 10 questions. All observed reductions retained exactly the joint Drive set. This sample supplies no estimate of the benefit of restoring an exclusion.

The 13 reductions removed 22 source occurrences and 28 references across influence, grounding and expression. Five reductions changed more than one channel. The compiler assembles visible records from the union of referenced IDs and permits at most one entry per channel per ID. Under these constraints, exhaustive enumeration of the channel subsets consistent with each reduction's margins bounds the number of removed occurrences referenced in multiple channels at 5–6. The anonymous counts do not identify every link or measure effects on downstream answers.
