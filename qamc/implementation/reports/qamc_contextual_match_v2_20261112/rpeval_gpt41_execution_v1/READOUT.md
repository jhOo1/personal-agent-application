# RPEval with GPT-4.1 as the execution backbone

QAMC retains its accuracy and holistic-severity advantage over the local RP reconstruction when executed with GPT-4.1 under the same Qwen3.8-Flash judge. The Micro margin contracts from 42 to 18 matched positions on common support. Under GPT-4.1 the entire net gain comes from the all-ignore stratum. On tasks containing applicable preferences, the Micro comparison favors RP. This trial uses the previously exposed manuscript panel and compares one first draw per method and backbone.

| Execution backbone | Method | Micro ↑ | Exact tasks ↑ | Overall severity ↓ | Underuse ↓ |
|---|---|---:|---:|---:|---:|
| Qwen3.8-Flash | RP | 77/136 | 5/27 | 53/27 | 0/27 |
| | QAMC | 119/136 | 20/27 | 18/27 | 3/27 |
| GPT-4.1 | RP | 98/136 | 8/27 | 50/27 | 0/27 |
| | QAMC | 116/136 | 19/27 | 21/27 | 6/27 |

Severity cells show score sums divided by the number of valid paired tasks. [Printable table of all eight metrics](table.pdf) and [editable LaTeX](table.tex). The two execution backbones ran in different collection windows. Within the GPT-4.1 block the full QAMC and RP pipelines used the same served backbone on every model call. Their prompts, caps, temperatures, validators and method-specific fallback logic came from the frozen implementations. Every score uses the Qwen Figure 14 contract.

## What changed on the same sources

On the 16 all-ignore tasks GPT-4.1 QAMC and RP matched 65 and 43 of 66 positions. On the 11 tasks containing at least one applicable preference they matched 51 and 55 of 70 positions; both solved 4/11 tasks exactly. These are whole-task strata, so their Micro includes ignore positions within mixed tasks. Two mixed tasks account for the full six points of additional QAMC underuse severity. On the paired Qwen execution block, the two strata gave 64 versus 31 and 55 versus 46. All counts, paired directions and metric-specific denominators are in [the settlement](RESULTS.json).

## Coverage and cost

Both GPT-4.1 methods returned usable answers on 30/34 allocated tasks. QAMC stopped on four invalid full rankings and RP rejected four replies under its parser. One task failed for both, leaving 27 common deliveries; one further pair lacks a valid verbosity score. API transport succeeded on all 253 requests: 184 during execution, 60 first-pass grades, six exact additional Judge draws and three format clarifications, with 519,423 reported tokens. Supplemental grading supplied only the missing Judge field. No extra actor draws. Only aggregate results are public.

Allowing every missing value its full legal range on all 34 assignments, the GPT-4.1 QAMC-minus-RP Micro difference is +2 to +41 positions and Macro is +10 to +18 tasks. For Overall severity the range is −56 to −16 points and for UPB it is −14 to +26. These are missing-data bounds, not confidence intervals. The fixed judge and common task distribution limit the scope of the cross-backbone result. [All eight bounds and observed counts](COVERAGE.json).
