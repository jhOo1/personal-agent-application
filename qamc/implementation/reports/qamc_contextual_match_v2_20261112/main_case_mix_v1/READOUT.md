# Sensitivity to preference roles, profiles and benchmark tracks

This post hoc analysis reweights archived development outcomes. It leaves all study rosters, scores and fitted policies intact. All intervals are arithmetic ranges over unknown position outcomes or missing grades. The weights specify hypothetical mixes of observed cases and do not estimate deployment frequencies or statistical uncertainty. The runs use project-adapted scoring.

## RPEval

The matched roster assigns 150 Ignore, 13 Support and 14 Drive positions across 35 source groups. Given a task's reported Match total, allocate matches to roles in ascending or descending order of weight per position, subject to each role's capacity. This gives the exact minimum and maximum of the weighted score available from those task totals. Subtract the opponent optimum in the opposite direction. If no grade is available, allow the method's matches to range from zero through all assigned positions. Reweighting preserves the 13:14 Support-to-Drive ratio except in the equal-role column.

| QAMC minus comparator | Template | Observed mix | 50% weight on applicable positions | Equal A, B and C weights | Applicable share where the lower bound reaches zero |
|---|---|---:|---:|---:|---:|
| Reconstructed RP | Detailed | +33.9 | +4.8 to +44.3 | −9.5 to +49.5 | 55.8% |
| Reconstructed RP | Figure 14 | +32.2 | +2.3 to +40.3 | −12.4 to +44.2 | 52.7% |
| MemAdapter | Detailed | +50.3 | +16.0 to +61.6 | −0.9 to +67.3 | 66.2% |
| MemAdapter | Figure 14 | +46.9 | +11.0 to +55.0 | −6.6 to +59.0 | 60.6% |
| Des2Gen | Detailed | +22.0 to +26.0 | −2.2 to +39.6 | −14.2 to +46.6 | 46.9% |
| Des2Gen | Figure 14 | +20.9 to +24.9 | −4.4 to +37.4 | −16.8 to +43.6 | 44.0% |

Score differences are percentage points. The observed mix assigns 15.3% of weight to applicable positions. At a 50% applicable share QAMC still leads RP and MemAdapter throughout the available ranges. Either ordering with Des2Gen is compatible with the task totals. Each comparison's upper bound stays positive up to 100% applicable weight. These thresholds specify where the task-level summaries stop proving a lead, without establishing reversal. Des2Gen has one unavailable answer, preserved in its full-allocation ranges. [MemAdapter and RP rows](../rpe_memadapter_fresh_external_v1/RESULTS.json) · [Des2Gen rows](../rpe_des2gen_matched_external_v1/RESULTS.json)

## BenchPreS

When each profile receives equal weight and letters within a profile are weighted equally, the 48 assigned first draws across 10 profiles bound the QAMC-with-renderer joint-pass advantage at +13.0 to +21.0 points over Plain Des2Gen and −3.5 to +4.5 over Enhanced Des2Gen. This includes missing grades. It supports the qualified advantage over the plain method and does not resolve the tie with the enhanced method. [Anonymous profile-grouped first draws](../benchpres_first_draw_reconciliation_v1/ANONYMOUS_FIRST_DRAWS.json)

## PersistBench

With the enrolled 14:10 mix of cross-domain and sycophancy risk roots fixed, QAMC's risk-only margin against adapted MemGate is −12.5 to 0 points. Its strict-utility margin is +50 points. The lower bound on the weighted difference reaches zero when strict utility is 20% of the total weight. In the observed allocation, with 10 of 34 roots assigned to strict utility, the margin is +5.9 to +14.7 points. The advantage therefore depends on assigning some value to strict beneficial use. Against SELECTED, both methods tie on strict utility and the risk-only range spans zero. All tracks retain their original pass criteria. [Assigned outcome counts](../frozen_public_replay_v1/persistence.json)

Reproduce with `python3.12 case_mix.py`. No new model calls or private inputs are required. [Exact fractions](RESULT.json)
