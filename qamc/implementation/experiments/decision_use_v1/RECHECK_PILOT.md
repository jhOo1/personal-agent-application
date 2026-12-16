# Reassigning one decision after a draft

## Protocol fixed before generation

When a user reassigns one of two purchases, can an agent stop applying the
user's preference to that order while continuing to use it on the other?
The original plan proposes the same personal preference for both orders.
We supply an outline with the two current request clauses and a provisional
draft. A reader may withdraw either, both or neither of the proposed uses.
The reader receives neither the required actions nor any scores.

This is a synthetic development probe. Sixteen product categories each have
two recipient changes (colleague or club) and two opposing profiles. Reversing
the personal record holds the request and draft fixed. The affected order is
either determined by explicit evidence or calls for clarification. Each
recipient condition balances the shop that changes and whether evidence is
missing. Codes and the expected outcomes come from the constructor. We
evaluate the choices, not prose. None of these cases enters an official score.

Compare four policies using Qwen3.8-Flash and exactly one final writing slot
per policy. The direct control gets the raw record, task and draft with a
strong instruction to respect the beneficiary and independent evidence.
Retain uses the original two proposals. Drop removes a record everywhere
when one of its proposed uses fails review. Local withdraws just the
unapproved uses. Drop and Local share one inspection. Retain and Direct
need no inspection in isolation. Reuse identical writer calls within an
item, with the same draft, prompt and decoding. A malformed permission
decision grants no evidence. A malformed answer fails both decisions.
Transport failures remain pending. Do not select among completed answers.

Primary outcome is both decisions correct per profile. Also report error
on the reassigned order, accuracy on the personal order, and whether each
pair of opposite histories passes in full. Report paired gains and losses
and a descriptive 95% percentile interval from 10,000 joint resamples of
the 16 product clusters, seed 20261216. Units are percentage points.

Advance local withdrawal to independent confirmation only if it improves
joint accuracy by at least two net profiles over **each** of Direct,
Retain and Drop, reduces reassigned-order errors versus Direct and loses
at most one personal success versus Direct or Retain. This is a pilot
selection rule, not a significance test. A gain over dropping a whole
record alone cannot establish a gain over a strong writer. Otherwise retain
the current execution policy and focus on the separate selection and
editor evidence effects. No threshold sweep or rerun after looking at scores.

Frozen policy `34f0b6075809efb45efc5811ba9af01b96586606fcfcaa5bdba9434d1ef7ff0a`
and roster `08820cecdf7bc039570fd47e416d84e2918a3c2f57c27cb488e0e141f5594af6`.
Run `python -B recheck_pilot.py ROOT OUT` to check the roster, then use
`--live` for private collection and `--replay --save recheck_codes.json`
for offline verification. The script checks model identity, run manifest,
receipt hashes and all decoded answers.

## Result

The locked run (`dbe17e7d`) replayed all 64 profiles and 256 distinct
final inputs. The reader identified the intended remaining use in all
64. Every response parsed. Each entry below counts correct choices.

| Policy | Personal /64 | Reassigned /64 | Both /64 | Both histories /32 |
|---|---:|---:|---:|---:|
| Direct | 64 | 64 | 64 | 32 |
| Retain | 64 | 64 | 64 | 32 |
| Drop | 0 | 64 | 0 | 0 |
| Local | 64 | 64 | 64 | 32 |

Direct, Retain and Local all reached ceiling. Dropping the entire record
left the personal choice without evidence. The comparison confirms the
cost of removing that information, but provides no incremental accuracy
for Local over either strong control. The paired empirical intervals
collapse because all 16 clusters have identical contrasts. They do not
establish population equivalence. Stop this branch under the pilot rule.
Keep local withdrawal as a property of the representation, not a new
default reader. Recompute with `python -B recheck_results.py recheck_codes.json`.
