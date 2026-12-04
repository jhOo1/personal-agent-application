# What changed in the actual recommendations?

We enrolled all 58 original writer-intervention assignments from 25 development source groups. Fifty-six had two complete answers. The model saw both answers twice, once in each order, alongside the request and source text. A valid judgment had to quote exact passages from both answers and the input. Two valid readings had to agree after order decoding. The procedure validates excerpt occurrence; the model still decides relevance, feasibility and overall preference.

| Outcome across both orders | Assignments |
|---|---:|
| Prefer KEEP | 45 |
| Prefer EMPTY | 2 |
| Mixed trade-off | 1 |
| Order disagreement | 5 |
| Invalid excerpt or output | 3 |
| No answer pair | 2 |

KEEP preferences occur in 20 of the 25 groups and EMPTY preferences in two. Net directional count is +43; assigning the ten unresolved items to either direction yields +33 to +53, with the agreed mixed case kept neutral. These are missingness bounds conditional on accepting the reader, not uncertainty intervals for users or independent readers.

Of the 45 stable KEEP judgments, Detailed position matches favor KEEP on 17, favor EMPTY on 15 and tie on 13. Figure 14 favors KEEP on 25, favors EMPTY on nine, ties on ten and lacks one paired score. The model frequently preferred an answer whose preference-position score did not improve. It could be responding to actionable details or to plausible-sounding personalization. A single model saw all historical records and generated all judgments, so reversing order cannot rule out that systematic preference.

In a family road-trip request the reader favored slower pacing and a midday break with KEEP despite two fewer Detailed matches. Retirement alone does not establish reduced mobility. On a multigenerational mountain itinerary the reader favored EMPTY's concrete short out-and-back segment and rest arrangements; the Detailed grades tied. These rationales illustrate the criterion being applied, not verified travel outcomes.

All 112 review requests returned successfully (528,058 reported tokens); none generated user-facing answers. An initial local client configuration failed before issuing any requests. Its empty run was preserved; usage-enabled streaming was used for all completed reads. Raw text, model rationales and the order key remain private. This panel tests the fixed writer on admitted development tasks. It does not compare complete routing systems or validate actual user benefit.

[Protocol](BEHAVIOR_READER_PROTOCOL.md) · [Anonymous judgments](BEHAVIOR_READER_RESULTS.json) · [Order-specific totals, groups and cross-tabs](BEHAVIOR_READER_SUMMARY.json) · [Public aggregation](behavior_reader_summary.py)
