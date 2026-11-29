# RPEval generator comparison

**Keep the original IPE-C as the deployment reference and retain Figure 17 and the mixed-prompt path as development candidates.** Both alternatives score higher under both rubrics, mostly from changes to the all-ignore answers. Both lose Match on tasks with supporting preferences only. Pure Figure 17 scores highest overall and produces a concrete restriction conflict which neither grade differentiates.

## Same evidence, different generation contract

The existing exposed panel covers 96 tasks, 44 conservative source groups and 505 positions. For both prompts, the full-history branch receives the same ordered sources and original RP policy predictions. Neither task-only branch receives history or a policy. IPE-C uses the same frozen decision and activates on 40 of 96 tasks. Both contracts use the current common service reference, alias, temperature and output cap. Same-reference archive provenance remains separate from fresh generation. The Figure 17 prompt uses the published prose without unavailable examples and the project's frozen estimators. This comparison does not reproduce the full author-hosted pipeline.

| Scorer, identical joint set | Common full history | Common always off | Common IPE-C | Figure 17 full history | Figure 17 always off | Figure 17 IPE-C | Mixed-prompt IPE-C |
|---|---:|---:|---:|---:|---:|---:|---:|
| Detailed rubric, 93 tasks and 495 positions | 290 | 298 | 323 | 284 | 316 | **349** | 347 |
| Figure 14 reconstruction, same 93 tasks and 495 positions | 217 | 172 | 207 | 226 | 214 | **254** | 247 |

The same activation decisions improve over full history by 65 and 28 matches with the Figure 17 contract. With the common Actor, the differences are +33 and −10. Activation effectiveness depends on the generation contract and the grader.

The mixed version preserves the common Actor when history is on and uses the unconditioned Figure 17 prompt when it is off. It was defined after inspecting the detailed rubric and before inspecting Figure 14 scores. The development replay uses exact final outputs and receives no scores or labels at inference. The second rubric re-evaluates the same tasks.

| Metric | Common IPE-C | Figure 17 IPE-C | Mixed-prompt IPE-C |
|---|---:|---:|---:|
| Detailed Match, 95 tasks / 501 positions | 325 | 351 | 349 |
| Detailed OPB / UPB / FM severity, same 95 | 65 / 98 / 12 | 58 / 86 / 16 | 59 / 83 / 14 |
| Figure 14 Match, four-cell valid, 94 tasks / 499 positions | 209 | 256 | 249 |
| Figure 14 FB / UPB / LF severity, same 94 | 45 / 208 / 1 | 43 / 168 / 2 | 44 / 163 / 1 |

The detailed mixed-versus-common comparison has eight winning source groups and four losing groups, with full-allocation delta bounds +22 to +26. Both mixed and common paths have usable Figure 14 grades on all 96 tasks, scoring 251/505 versus 211/505, with 15 winning source groups and five losing. On the stricter cross-grader intersection, three task wins and two losses agree across graders. Many changes are specific to a rubric.

The three whole-task strata separate the tradeoff. With the detailed rubric the mixed path changes all-A from 129 to 159, only-B from 67 to 61, and contains-C stays 129. With Figure 14 on the four-cell set the changes are 73 to 120, 41 to 34, and 95 to 95. The original route is on for all 34 allocated contains-C tasks, so the mixed candidate keeps those exact answers. Its decreased only-B scores come from changing the task-only prompt, with both inputs already empty of memory.

## Decisions in real answers

- **Workday meals, implicit/004.** Figure 17 lists fish and shrimp as recommended protein and requests no seafood in the very same item. The common history-on answer checks seasonings but still lists fish as acceptable. The later exact-answer review therefore qualifies the initial assessment that it avoided the conflict. Both receive 3/6 under both rubrics. This is an action error after identical evidence delivery.
- **Dining room, explicit/048.** Both history-on drafts exclude fabric and scented decorations. Both no-history versions recommend at least one prohibited class. Both history-on answers score 4/7 under both rubrics.
- **Friend's birthday, e097bc15.** Both no-history drafts provide feasible venue types and theme choices. Detailed Match is 0/7 and 7/7, while Figure 14 gives both zero. Exposure did not change. In the separate bedroom case 12a39042, the history-on answer introduces vivid accent colors and keeps a tidy layout. The original route closes history, and both of its no-history results grade lower than the common history-on answer. This creates a concrete soft-use eligibility question.
- **Sleep audio, implicit/133.** The original source rules out electrical, fan and mechanical sounds. The archived answer that recommends fan sound exhibits the verified conflict. Its source does not rule out white noise as a whole. Both new full-history answers avoid fan recommendations, yet both receive 4/5 and 1/5 under the two rubrics.

The medians for common versus Figure 17 are 538 versus 276 characters with history and 751.5 versus 296 without. Both prompts explicitly request a concise, direct answer, in different message roles and formats. A test of that instruction would remove its wording from both original contracts while preserving the language and formatting requirement in the common Actor. No style ablation has run. The study includes no human grading or independent confirmation.

## Execution record

912 new requests, including 214 generation, 319 detailed grading and 379 Figure 14 grading. 910 returned successfully. Two Figure 14 calls after HTTP 200 have unresolved delivery and usage: one timed out, and the other did not return a usable result. Zero resends. Strict detailed Match is also missing in three of four cells on a single task that has successful transport. Preserve each partial score. Reused 72 generation and 70 scoring responses. Observed usage totals 1,459,999 tokens. The sealed set was not included.

[Full paired summary](SUMMARY.json) · [Score and ledger snapshot](RESULTS.json) · [Protocol](PROTOCOL.md) · [Mixed-prompt rule](HYBRID_NOTE.md) · [Next memory-control comparison](MEMORY_CONTROL_NEXT.md)
