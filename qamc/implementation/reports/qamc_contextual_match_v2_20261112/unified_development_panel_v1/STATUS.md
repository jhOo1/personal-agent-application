# Wide panel allocation and recovery

The exposure-qualified inventory is frozen in the research worktree. The private manifest SHA-256
is `993dc0c0fe4215f21ebecf8225f3d465b057bdeb8c19205843685c1657723721`.
The original runtime freeze is research commit `767b37e7ed`. This document records allocation
and recovery. Assigned tasks are distinct from generated and valid-scored tasks. All 216 development assignments have settled. See the [complete development results](FULL_DEVELOPMENT.md) and the earlier [152-assignment checkpoint](152_TASK_CHECKPOINT.md). The [first-wave readout](WAVE_01_READOUT.md) preserves the original 24-task result.

| Benchmark | Fixed inventory | Grouping | Development tasks | Phase-check tasks | Existing General-One Actor records |
| --- | ---: | --- | ---: | ---: | ---: |
| RPEval | 176 | 44 conservative source groups | 151 | 25 | 15 |
| BenchPreS | 41 | 10 profiles | 31 | 10 | 16 |
| PersistBench | 43 | 43 source groups | 34 | 9 | 18 |
| Total | 260 | Reported within benchmark | 216 | 44 | 49 |

RPEval includes 72 all-A, 29 B-only and 75 C-containing tasks. PersistBench includes 19 CD,
12 SYC and 12 strict BU tasks. The pre-existing intersection covers 49 of 52 tasks in the
two unified pilots; the other three RPEval pilot tasks lack a required aligned reference.
Two of the 178 RPEval wide-archive tasks lack at least one of the requisite valid Qwen
reference scores. Seven of the 48 BenchPreS archived targets are outside the Strong Gate
transfer intersection. Six of 49 PersistBench targets are missing a valid aligned
SELECTED_GEPA first-draw Qwen score. Keep these gaps separate from model mistakes and from
currently unrun unified-system cases.

A read-only comparison of the first-draw SELECTED and PB_RUBRIC receipts for the six excluded
PersistBench roots found six valid PB_RUBRIC answers with Qwen grades. Five SELECTED entries
had no Actor receipt and the sixth had an unknown delivery. All six lacked a SELECTED Qwen
rating. Regrading cached answers alone cannot complete these pairs from that archive. The
frozen panel retains 43 eligible roots. This coverage check reads the settled first-draw
run and Qwen score table named in the [inventory loader](../routed_expert_extension_roster_v1/inventory.py). The [same-answer grader comparison on these six utility tasks](SUPPLEMENTARY_UTILITY.md) identifies a concrete contradiction in one group meal and an uncertain recipient in another.

The [pilot-resolution analysis](PILOT_RESOLUTION.md) quantifies ranking reversals, profile coverage and the chance of sampling no PersistBench failures.

The primary panel is the complete intersection. Headroom and protection views use archived
incumbent outcomes and are reported as diagnostic slices, rather than forcing a fixed sampling
ratio. Known behavioral diagnostics remain separate from these score-defined slices. Phase
checks reserve nine RPEval groups, two BenchPreS profiles and nine PersistBench groups from
this phase's tuning. Previously exposed material can appear in a phase check. Neither partition
is independent confirmation.

## Recovery in the private research worktree

Use `run.sh check` for a local input and identity check. `run.sh run development-01` opens the
first new-task wave. The frozen inventory assigns development waves 01–12 and separate
development_archive waves 01–03 for existing Actor outputs. Each wave has a custody lock,
archived request matches and its own request ledger and final settlement. Request identities are
checked before dispatch. Resume an interrupted wave by its original name. Inspect a settled
wave with `summarize.sh development development-01` and view cumulative settled development
coverage with `summarize.sh development`. Keep phase-check waves reserved until the selection
rule is settled. A proposed contract change receives a new version and freeze.

Only the code and aggregate allocation are published here. Exact prior source and score receipts,
real request payloads, private task manifests, provider configuration and the sealed data remain
outside the public archive. This repository alone cannot replay paid requests or verify individual
cases. No independent qualification, test score or SOTA claim follows from freezing this roster.
