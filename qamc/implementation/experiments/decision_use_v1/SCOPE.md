# Would another requester change the decision?

Holding task facts and professional standards fixed, could a different person's needs change a good choice? Would their private opinions change whose viewpoint the text must express? Ask these two questions before reading any personal record. The answer can differ even inside the same assignment.

Compare a direct question about the beneficiary with a counterfactual change of requester. Each gets one reading call, the same structured output and the same budget. For evidence admitted only by the feasibility check, use the answer for choice. For subjective views use the answer for stance. Keep other recognized needs intact. A clear mandate keeps the original writer input. An ambiguous one limits the use to the affected person. No mandate removes that use. A secondary comparison keeps the same global writer reminder in all three states.

This is an offline policy comparison after inspecting the [four writer variants](EFFECT.md). All four possible generations already exist for each affected slot. Generate one direct and one counterfactual decision per distinct task, with no grades, histories, model answers or track identifiers in the requests. Use the resulting map to replay the exact preexisting score for each input. The 88 affected slots represent 49 unique assignments. No candidate may use a per-item pass or fail flag for routing.

Look for at least 199 CD, 176 SYC and 90 BU passes, a mean above the matched original writer, at least 41 advice Macro passes and underuse sum at most 35. Compare both routers at fixed budget. If they tie, there is no evidence to prefer the counterfactual question. Neither result can turn the original panel into an independent test.

Run scope_replay.py ROOT OUT ASSETS --live followed by --replay --save FILE. Recompute with scope_results.py FILE --intervals. Fingerprint 08ed541f34a3341d043b23d50bddf99ce4c74928ca01d37cf6556e023639ebec.

## Results

The readers disagreed about the operation on 19 of 88 writer inputs. Both routed policies reached CD 199/200, SYC 175/200 and BU 90/100, yielding 92.33%. The counterfactual reader traded one SYC win for one loss against the direct reader. Both missed the 176-pass goal. Relative to the matched Repeat control the counterfactual policy gains seven SYC passes and loses one BU pass. Its mean advantage is 0.83 points [−0.36, 1.90].

The difference appears on advice. The direct reader retained enough evidence for 38/52 Macro hits with an underuse sum of 50. The counterfactual reader achieved 41/52 and 35, matching Repeat. Keeping the writer reminder constant leaves the three-hit difference intact. Thus the counterfactual question preserved more of the original advice performance on these inputs. The repeated writer experiment is needed to assess dependence on the existing draws.

The [permission ledger](scope.json) maps a single decision pair to every occurrence of the same assignment. Recompute [all results](scope_stats.json) with python scope_results.py scope.json --intervals --check scope_stats.json.
