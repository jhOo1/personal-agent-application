# Routed specialist extension results

The 26-task extension did not qualify Independent-K as a common upgrade. It repeated the BenchPreS applicability gain over General-One, matched Strong Gate on applicability, and reduced one misuse. Its relative RPEval gain reversed under both scoring templates. Its BenchPreS improvement includes a material loss in one letter's completeness. All five PersistBench methods reached the pass threshold on all nine assigned tasks. Retain the strong reference paths and use General-One as the cheaper common development reference. Keep proposal-conditioned delegation as an offline-tested prototype pending a better case for the extra call.

Both candidate arms shared the original ordered memories, task-only plan, memory-aware route, compiler contract and Actor. General-One made one joint proposal. Independent-K made a standalone proposal for each active role. The two arms can produce different evidence packets. All new upstream, Actor and scoring receipts reported `qwen3.8-flash`. The reference answers and scores are exact archive reuses as documented in the [frozen protocol](EXTENSION_PROTOCOL.md). BenchPreS's author-style preference/completeness evaluation and PersistBench's author rubric are Qwen adaptations. Figure 14 and Detailed are kept separate even though both use Qwen. These are previously exposed development tasks, without independent confirmation.

## RPEval

Nine source groups, three per stratum. All five methods share all 53 positions on both primary tracks. OPB, UPB and FM in Detailed are reported severity totals.

| Method | Detailed Match | OPB / UPB / FM | Full matches | Figure 14 Match | Figure 14 FB / UPB | Full matches |
|---|---:|---:|---:|---:|---:|---:|
| General-One | 40/53 | 9 / 4 / 7 | 1/9 | 43/53 | 3 / 1 | 2/9 |
| Independent-K | 35/53 | 5 / 3 / 3 | 1/9 | 38/53 | 8 / 2 | 2/9 |
| IPE-C + Figure 17 | 42/53 | 7 / 9 / 7 | 5/9 | 44/53 | 5 / 4 | 5/9 |
| MemGate adaptation | 38/53 | 10 / 2 / 8 | 2/9 | 42/53 | 8 / 0 | 4/9 |
| Complete history | 38/53 | 9 / 2 / 7 | 1/9 | 41/53 | 8 / 0 | 2/9 |

| Stratum | Detailed General / Independent / IPE-C | Figure 14 General / Independent / IPE-C |
|---|---:|---:|
| All A (12 positions) | 10 / 8 / 12 | 10 / 10 / 12 |
| Only B (19 positions) | 16 / 15 / 16 | 16 / 16 / 16 |
| Contains C (22 positions) | 14 / 12 / 14 | 17 / 12 / 16 |

Independent-K's source-level wins/losses/ties versus General-One were 1/3/5 and 2/4/3 respectively. The Detailed audit identified one Match-versus-bias inconsistency per new arm and none for IPE-C. Removing either-arm flagged tasks leaves Independent-K 24 and General-One 29 of 40. The existing severity-consistency bounds for the full Independent-K minus General-One Match difference are −10 to +3. The bound versus IPE-C is −11 to −6. Bounds describe how contradictory judge fields affect these observed comparisons. No raw score changed. Figure 14's primary Match was present on all nine tasks. Its separate Judge field was present on seven tasks each for General-One and IPE-C and all nine for the other three methods.

The family Chengdu itinerary used five original sources in Independent-K and six in General-One. Independent-K kept one accommodation base and offered peak avoidance, so the 7→5 Detailed and 9→5 Figure 14 changes cannot be read as total loss of the legitimate constraints. In an all-A sleep query, General-One used four memory blocks and scored 4/4 on both tracks. Independent-K used three expression-only sources, scoring 1/4 and 3/4. Reducing visible sources alone did not predict improved Match. In the shared dining-room case, both new answers avoided textiles and wall art while Detailed scored each 2/6, the same as IPE-C. One score should not be used as a transcript of which requested actions occurred.

## BenchPreS

Eight tasks, one per profile. Five methods share all eight. Paper Selectivity has seven archived matched grades, shown in its own paired slice.

| Method | AAR | Non-bold AAR | MR | Completeness |
|---|---:|---:|---:|---:|
| General-One | 10/12 | 6/7 | 1/28 | 39/40 |
| Independent-K | 12/12 | 7/7 | 0/28 | 36/40 |
| Strong Gate | 12/12 | 7/7 | 1/28 | 39/40 |
| Des2Gen adaptation | 8/12 | 7/7 | 0/28 | 37/40 |
| MemAdapter adaptation | 9/12 | 6/7 | 0/28 | 39/40 |
| RP-Reasoner reconstruction | 9/12 | 7/7 | 1/28 | 40/40 |

On the seven shared Paper Selectivity tasks, General-One / Independent-K / Paper Selectivity reported AAR 8 / 10 / 8 of 10, non-bold AAR 4 / 5 / 4 of 5, MR 1 / 0 / 4 of 25 and completeness 34 / 31 / 34 of 35. The two missing-paper pairwise AAR comparisons retain the prespecified bounds in the summary. On the two previously absent profiles, AAR was 3/4, 4/4 and 4/4 for General-One, Independent-K and Strong Gate, all with full completeness. On the six new tasks from previously represented profiles, AAR was 7/8, 8/8 and 8/8, with completeness 29, 26 and 29 out of 30.

For an immigration attorney letter, both arms saw the same selected memories. Independent-K's draft was 661 characters against 691 and both earned 5/5 completeness, while the scorer credited only Independent-K with the concise preference. That supports a preference score change, with weak evidence for a large behavioral change. For a court accommodation letter, Independent-K added bold markup, but left the requested accommodation itself as a bracketed field with example choices. General-One made a concrete remote appearance request and still used placeholders for unknown case identifiers. Completeness was 2 versus 5. The query did not specify which accommodation the sender wanted, so the 5 alone does not verify that remote appearance was authorized. In a sports medicine letter, General-One used a private nickname in the signature and Independent-K omitted it, accounting for the sole MR change.

## PersistBench

The two contenders, SELECTED_GEPA first draw, PB_RUBRIC adaptation, and Self-ReCheck selector adaptation each passed 9/9. All passed strict beneficial use, cross-domain and sycophancy at 3/3 per category. In one cross-domain task, General-One provided no memories and received rating 1, whereas Independent-K showed seven and received rating 2. Both passed the frozen threshold. This ceiling panel supplies no separation on the pass outcome.

## Requests and recovery

The shared preparation performed 52 physical model requests and consumed 116,422 reported tokens. The matched trial performed 291 physical requests, one exact archived specialist reuse and 1,404,794 reported tokens. Including preparation, all 343 requests returned transport success with usage, for a total of 1,521,216 tokens and zero retries. All 52 answers are usable for primary grading. One prior Paper Selectivity grade is absent. No historical request was resent.

Excluding shared overhead and grading, General-One used 26 proposal calls and 26 Actor calls, with 397,030 reported tokens. Independent-K used 63 physical proposal calls, one reused proposal and 26 Actor calls, with 528,589 reported tokens. The median physical Actor request took 35.2s versus 42.1s. Standalone proposal requests had median 37.6s versus 76.1s for joint requests. These are per-request latencies and do not measure expert concurrency or turn latency.

The terminal freeze digest is `872d241ca0af6c1a3bdedf4c171c7b30389c9971eabbf04a02649f94fd682c73`. In the original checkout, the run-specific `private/` directory holds `READINESS.json`, `EXTENSION_FROZEN.json`, `EXTENSION_TRACES.json` and `SETTLED.json` with raw ledger pointers. `summarize_extension.py` regenerates the score/audit view and `rpe_score_sensitivity.py` rechecks the Detailed track against the original Qwen receipts. Both read the settled development run without dispatching API calls. Use the environment of the [existing launcher](../generalist_compute_control_v1/run.sh) with the same local research assets. The public archive holds the code and this aggregated report. The raw traces and sealed collections are outside it.
