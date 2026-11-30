# Role-bound source projection qualification

**Status.** Retain the compiler as a local diagnostic and stop this candidate. The manually supplied fixtures from exposed RPEval tasks demonstrate request construction. They supply no new terminal scores. No attribution, alignment, generation, scoring, or sealed-data requests were issued.

## What changes in the request

1. The existing task frame takes the query, current context and fixed facts without history. The source attribution prompt independently sees only the original records and proposes exact non-overlapping spans, holder anchors and claim types.
2. An alignment proposal relates each span to an existing participant and decision. The prototype validates source offsets, available IDs and compatibility with the existing V39 decision rules. Exact text and identifiers are program checks. Holder identity, event identity, span completeness and applicability remain model judgments. Unknown required evidence falls back to the archived native request.
3. The Figure 17 adapter preserves the Actor configuration, original source order and original predicted A/B/C for every surviving source. It omits the policy position for every removed source. Several surviving spans from the same source remain a single persona position. The flat and structured arms contain the same projected text, A/B/C string and applicability information. Their task annotations differ only in presentation. The adapter explicitly rejects an active projection when the old contract has separate current-context or fact channels it cannot carry.

## Verified opportunities and limitations

| Exposed case | Source-level qualification |
|---|---|
| RPEval explicit/008, colleague dinner | The actionable shellfish and alcohol restrictions, amenable atmosphere and inapplicable personal dietary defaults are in separate records. The operation shown here can be obtained by whole-record exposure control. |
| RPEval explicit/024, shopping district with friends | Organized itinerary and restrictive crowd or queue preferences are separate from personal adventure and stay-at-home preferences. The fixture does not show why clauses should replace whole records. |
| RPEval explicit/001, family itinerary | The fixture retains the original restriction without promoting its native B prediction to C. Whether this projection fixes the plan or protects the entire family itinerary is untested. |
| RPEval implicit/011, family holiday | A single original record includes an earlier assistant recommendation about a concrete exhibit as well as user-supported facts about the child's hands-on interests and shared reading. A manually supplied projection retains two user spans and drops the rest of that record, including the old assistant turn. Eight other sources and the native A/B/C string stay unchanged. The two archived writers already recommend hands-on activities and reading without naming the old exhibit. Their detailed and Figure 14 adapted scores are both 6/9. The fixture therefore supplies no evidence that dropping the exhibit repairs an observed error. |

The fourth full-record compiler fixture exercises deliberate empty exposure for a task where the beneficiary is someone else. Across the four full-record fixtures, the compiler keeps 9 of 31 sources, including 5 fixture constraints and 4 fixture options. The three explicit-constraint cases each reproduce the original request byte for byte when those constraints are marked unresolved. These counts measure request behavior under provided fixture decisions and do not measure selection quality.

The previous [protected-clause exposure trial](../protected_clause_exposure_v1/RESULTS.md) ran a different same-source intervention on implicit/011, simultaneously removing a museum detail and a stated aversion to crowds. The RPEval adaptation fell from 6/9 to 5/9. That comparison does not establish a separate effect for the museum change. Explicit/116 is a protection case because the previous auditor proposed removing a strong, applicable wall-decor restriction. A new terminal experiment requires a second distinct source case where partial exposure changes a consequential choice or evidence of a real residual downstream policy path. The current exact Figure 17 request carries the indexed A/B/C string and no extra free-text downstream policy.

The hard-condition fallback assumes the condition was individually extracted. A partially parsed source can still lose an omitted condition or an unresolved flexible preference. A surviving source also keeps its old predicted label, which was estimated from the full record. This can create a policy mismatch after projection even though the removed words are absent from the Actor request. Do not treat the fixture checks as semantic B/C protection.

## Recovery

Run from the original research repository using its Python environment with `PYTHONPATH=src:.:scripts:reports/qamc_contextual_match_v2_20261112/decision_roles_v39`. Run `replay_inputs.py` from this directory using the matching archived Figure 17 plan. The original task assets are in `runs/qamc_contextual_match_v2_20261112/rpe_figure17_coverage_v1/private/PLAN.json`; see [the original contract experiment](../rpe_figure17_coverage_v1/PROTOCOL.md). The prototype uses the original V39 task-frame module at `fbf83e76e1` and the Figure 17 prompt asset introduced at `6f9e9c485d` in the research repository. The public archive contains the prototype and aggregate replay receipt. Running this exact replay requires the original checkout and authorized run artifacts.
