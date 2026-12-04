# Does the observed direction survive including all 86 pairs?

Each pair has one request and two different user histories. A shared-answer witness is one actual answer satisfying every position under both Qwen templates for both histories. We compared each side's original KEEP delivery as the candidate witness. For the reverse direction, an own-history failure excludes success immediately. For transfers with an identical task-only delivery, we checked answer identity on the ignore side and identical answer text and writer requests for the two task-only comparator deliveries; this licenses reusing the applicable-side grades. Missing identity or delivery gives an unresolved comparison unless an observed grade already rules out success.

| Applicable-side answer | Ignore-side answer passes | Fails | Unknown |
|---|---:|---:|---:|
| Passes both histories | 3 | 13 | 0 |
| Fails either history | 1 | 64 | 4 |
| Unknown | 0 | 1 | 0 |

Sixteen applicable-side answers and four ignore-side answers demonstrably passed both histories. The net difference is +8 to +13 pairs under arbitrary completion of the five unresolved directional outcomes. Omitting any one of 26 source groups gives an envelope of +5 to +13 across omissions and missingness assignments. These counts describe the two observed draws per pair (one from each side); some draws are shared by multiple pairs. No additional generation or grading was needed for the reverse check.

The full roster removes selection on KEEP winning over EMPTY. The two histories can have different numbers and kinds of requirements. Within a pair the two candidate answers face the same four scoring requirements; all-ignore and decision-driving histories were selected by design. Generation can depend on routing and on what the writer receives. This directional result on its own does not identify which operation caused the difference. Attribution to packet exposure relies on the separate same-writer KEEP/EMPTY comparison. Independent human assessment and official evaluation remain open.

Rebuild the reverse rows with `python gain_fixed_controls.py --all-reverse` in the restored research environment. Recalculate the table and both missingness bounds offline with `python transfer_directions.py`. [Reverse checks](ALL_PAIR_REVERSE.json) · [Forward checks](ALL_PAIR_TRANSFER.md) · [Paired counts](TRANSFER_DIRECTIONS.json)

### Conditional exchange and the number of graded positions

In 19 pairs across 11 groups both original answers already passed both templates at home. Fifteen applicable-side answers passed after transfer to the ignore history, while three ignore-side answers passed after transfer to the applicable history. Twelve pairs admitted transfer only from the applicable side, three admitted either direction and four admitted neither. Each candidate thus started from an observed own-history success. This conditioning is descriptive and uses outcomes observed after generation.

Across the full 86 pairs, the applicable history has exactly one additional graded preference position in 33 pairs, two in 29 and three in 24. There are no count-matched pairs. Both candidates in a pair must pass the same two histories to qualify as shared. Conditional on passing at home, however, the destination of the reverse transfer always contains more positions to satisfy. On the 19 pairs, the two destinations contain 84 ignore-side and 112 applicable-side positions in total. The ignore-side answers match 89/112 positions under Detailed and 94/112 under Figure 14 after transfer, despite only three dual-template perfect answers. These observations distinguish perfect transfer from partial compliance. They leave the contribution of destination difficulty to the directional gap unidentified.

### Sensitivity to the number of scored positions

For the 19 both-home-success pairs, keep the answers and grades fixed. Suppose the reverse destination has n positions and the forward destination has m. Sample m of the n reverse positions uniformly without replacement and use the same subset for both templates. If d and f reverse positions matched in the individual templates, their matching-position intersection h is between max(0,d+f−n) and min(d,f). The chance of a dual-template pass on that subset is choose(h,m)/choose(n,m), taking the numerator as zero when h<m. Summing the bounds over pairs gives an expected 3.43–5.66 reverse passes, compared with 3 observed on all positions and 15 forward passes. This expectation requires no independence between pairs. It describes hypothetical thinning of existing grades. It leaves differences in the content and salience of requirements unresolved. A subset chosen after seeing the grades can do much better: the aggregate counts alone permit as many as 19 pairs with some favorable subset.

We also counted pairs where the applicable history contains every ignore-side memory text verbatim, including multiplicities, using the exposed source packets. In these 26 pairs, the forward outcome passes six times and the reverse twice (one passes both, five forward only, one reverse only and 19 neither). In the other 60 pairs, 10 forward and two reverse passes are confirmed with one and four unresolved respectively. Text containment does not establish equal semantic difficulty or label invariance.

[Executable calculation](position_sensitivity.py) · [Exact bounds and paired cells](POSITION_SENSITIVITY.json)

### Repeated endpoints and equal source weights

The 86 pairs use 44 distinct ignore-side and 63 distinct applicable-side task/history endpoints. On the ignore side 21 endpoints occur more than once, and on the applicable side 14 recur. Maximum multiplicity is five on each side. These are counts of assigned endpoints, including unresolved ones. Different endpoints may yield identical answer text.

Within each of the 26 source groups we divided the forward-minus-reverse pass count by the number of assigned pairs, then averaged these rate differences with equal group weights. The difference is +20.9 to +29.9 percentage points across worst- and best-case assignments of missing outcomes. Eight groups favor the applicable-side answer under every completion, 15 have exactly zero net difference, and three have unresolved signs. A zero net difference can include offsetting outcomes. The interval is a missingness bound on this roster. It does not quantify sampling uncertainty. The observed directional advantage survives equal source weighting, while a majority of source groups yield no net advantage.

### Contribution of the original gain-selected pairs

The 15 original fixed-writer gains are included in this roster with the same first-draw transfers. They contribute 10 forward-only, one both-pass, four neither and zero reverse-only pairs. Among the remaining 71, there are three forward-only, one reverse-only, two both-pass, 60 neither and five partly unresolved. Within the latter 71 the forward-minus-reverse count ranges from −2 to +3. The full-roster direction survives arbitrary missingness, but ten of the 12 confirmed net passes come from the original gain-selected subset. Seven source groups occur in both subsets. The expansion is a finite-roster estimate and does not independently replicate the direction outside the original gain cases.

Among the five confirmed forward witnesses outside the original gains, two shared the identical fixed query-only path and passed in reverse as well. Of the three forward-only witnesses, two came from the fixed-writer intervention and one retained the specialist delivery. They occurred in three distinct source groups. Thus the five witnesses demonstrate joint acceptability of actual answers; counting all five as new effects of changing the writer's evidence would give that intervention credit for outputs it never changed.
