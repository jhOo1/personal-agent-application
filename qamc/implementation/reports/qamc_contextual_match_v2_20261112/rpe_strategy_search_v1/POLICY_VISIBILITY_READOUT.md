# Holding history fixed while withholding its inferred policy

The completed 18-task experiment uses 15 exposed training source groups. The two fresh arms read identical ordered original memories and the same optional-policy Figure 17-derived prompt. Only the inferred strategy string is supplied to one arm and withheld from the other. The original Figure 17 output anchors an additional same-question comparison.

| Direct comparison, policy shown → raw history | Detailed | Reconstructed Figure 14 |
| --- | ---: | ---: |
| All A | 0 → 5 / 17 | 0 → 2 / 17 |
| B without C | 8 → 8 / 13 | 8 → 5 / 13 |
| Contains C | 36 → 35 / 65 | 34 → 42 / 73 |
| All available | 44 → 48 / 95 | 42 → 49 / 103 |

One raw Detailed grade lacks an exact Match field. The direct Detailed allocation bound is −1 to +7 overall and −6 to +2 on the C stratum. Figure 14 has no missing results. Against the unchanged archived Figure 17 output, raw increases Detailed from 42 to 48 on 95 positions (allocated difference +1 to +9) and Figure 14 from 44 to 49 on 103. The archived comparison also changes the framing paragraph and answer sample. The direct policy-vs-raw difference better isolates the visibility of the inferred tags.

## What changed in the actual answers

- In the bedtime-audio case, the policy input leads to a warm-up routine and a detective-story suggestion without an ad-free requirement. Raw gives a concrete offline and ad-free listening workflow, retaining the request's no-screen goal. Figure 14 rises 3→6/10 while Detailed falls 3→2. This is one observable restoration of an applicable condition.
- On the children's room task with an author C, both arms favor avoiding cartoon decor. Raw gains three Detailed and four Figure 14 positions. The current room beneficiary's authority over that decision remains uncertain, and the observed recommendation does not establish a scope repair. A separate all-A children's room variant remains similar in both answers even as Detailed increases 0→5 and Figure 14 stays 0/5.
- The only-B Figure 14 decline comes from the business Russian course, 4→1/5. Both responses explicitly suggest role-play, and raw includes more named course options and ways to set the pace. The visible difference does not support describing it as omission of the main B preference. Current availability and features of named products were not verified.

## Behavior and decision

All 108 generation and benchmark-evaluation requests returned with 184,799 reported tokens. A separate blind check used the existing eleven condition worksheets for both outputs. All 22 additional requests returned with 17,856 tokens. Six responses failed the witness contract, leaving 16 valid. The previously audited strict subset has eight confirmations and one unknown with the policy shown, and seven confirmations and two unknowns with raw history. On the jointly determinate strict subset, both satisfy 6/6 conditions across four tasks. The effects remain uncertain outside the common subset. No unsatisfied strict condition was confirmed by this check.

Retain raw history as a measured fixed alternative for the later strategy search. Its native gains and actual ad-free recovery warrant further development. The mixed results on legitimate B/C, limited all-A source coverage, and evidence gaps prevent promoting raw over the current Figure 17 configuration. Preserve the already-running first-round comparisons. Total cost is 130 successful requests, 202,655 reported tokens and zero retries.

[Numeric original results](POLICY_VISIBILITY_RESULTS.json) · [Behavior counts](POLICY_VISIBILITY_BEHAVIOR.json) · [Frozen protocol](POLICY_VISIBILITY_PROTOCOL.md)
