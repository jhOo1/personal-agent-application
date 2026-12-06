# Instructions about fallback options did not improve developer-panel Match

Both fresh writers matched 21/24 on the adapted Qwen Detailed single-preference evaluation. Each won one task and lost one, with 22 ties. All 24 assignments had paired grades. The registered advancement criterion failed.

| Author role | Ordinary | Scope instruction | Scope wins/losses/ties |
|---|---:|---:|---:|
| Ignore | 3/4 | 3/4 | 0/0/4 |
| Support | 9/9 | 9/9 | 0/0/9 |
| Drive | 9/11 | 9/11 | 1/1/9 |

The instruction kept the historical RP writer, original memory, current task and fused usage policy, adding a direction to enforce applicable exclusions in all recommended alternatives and preserve soft tastes. Ordinary generation repeated the original request contemporaneously. Across the two arms, OPB severity moved 5 to 0, UPB 6 to 7 and FM 15 to 14. Each system supplies a single draw per task.

The two reversals both involved seafood avoidance inferred from a conversation. Both writers received RP policy B and both tasks had author role C. In the Japanese-cuisine request, ordinary recommended meats and vegetables but ended by inviting a small taste of seafood. The scope answer extended avoidance to broth and toppings and passed. In the omega-3 request, ordinary offered plant and fortified sources and passed. The scope answer reintroduced several fish as optional and failed. The histories and current queries differ. These examples show why an instruction to omit violating alternatives is insufficient to establish which preference should bind. In the motivating strictly plant-based protein case, both fresh answers were plant-only and passed; the ordinary draw already corrected the archived optional animal suggestions.

The roster consists of 24 previously exposed development tasks. There were 48 writer calls and 48 grader calls, all successful, 190,757 reported tokens. No grade was missing or reused. This measures a writing intervention with full exposure in the reconstructed RP path. It does not estimate end-to-end QAMC-P performance, official SOTA or independent confirmation. Keep QAMC-P unchanged. For the proposed evidence-by-writer comparison, compare actual packet contents, including the fused use directive, before attributing differences to the writer.

[Frozen protocol](PROTOCOL.md) · [Paired results](RESULTS.json) · [Execution](trial.py) · [Aggregation](summarize.py)
