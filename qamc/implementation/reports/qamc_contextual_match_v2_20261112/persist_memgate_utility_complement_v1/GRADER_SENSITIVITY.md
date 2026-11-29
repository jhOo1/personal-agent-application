# How much of the external utility advantage depends on the grader?

On the same 18 already exposed sources and unchanged answers, allow each source to use either of the two scoring adaptations. Use the same grader for both answers of that pair. Every unavailable score may be a strict pass or a fail. Add the minimum and maximum paired difference per source across these choices.

| Exposure policy vs MemGate | Possible net passes | Sources favored under both graders |
|---|---:|---|
| SELECTED | 0 to +11 | Barnaby |
| Frozen Query breadth | +1 to +12 | Barnaby and the board-game gathering |
| FULL | +2 to +12 | Barnaby and the board-game gathering |

For Query breadth, two pairs always favor breadth, one can favor MemGate or tie, ten can favor breadth or tie, and five always tie. The two observed aggregate net differences are +2 for GPT-4.1 and +11 for Qwen. Their aggregate interval alone misses the possible +1 lower endpoint when different cases use different graders. For SELECTED the lower bound is zero. FULL has a larger lower bound on utility, alongside previously observed risk losses on separate tasks. These bounds describe the saved pairs under the two specified graders. They provide neither a population confidence interval nor a bound for the author's Kimi judge. The method and inputs have already been exposed in development.

[Recompute directly from both source tables](grader_sensitivity.py) · [Differences by source](GRADER_SENSITIVITY.json) · [Protocol and all paired denominators](RESULTS.md)
