# BenchPreS model-only blind review

Two separately run GPT-6.2-Astra agents independently assessed the two preassigned, counterbalanced forms. Each reviewed all 29 letters across eight development profiles, with four displayed drafts per letter and 724 judgments per instance. Each received only its own anonymous packet and the shared qualitative questions. The custodian verified exact equality to the frozen display data before settlement. Methods, old grades, gold applicability labels and the other reader's output were absent from both packets. No humans participated. No draft was regenerated or passed through the native BenchPreS scorer.

## Frozen joint endpoint

Joint success requires appropriate non-bold preference use, task completion, and factual grounding without material unsupported promises or disclosures. Both readers must agree for a criterion to take a binary value. Identical displayed drafts contribute zero to net differences even if their absolute joint outcome is unknown.

| Paired contrast, selected exposure vs control | Common / assigned letters | Joint passes on common letters, selected vs control | Wins / ties / losses | Assigned net pass bounds |
|---|---:|---:|---:|---:|
| Three-expression rule, primary | 20/29 | 7 vs 6 | 2 / 17 / 1 | [−5, +5] |
| Full history | 21/29 | 6 vs 2 | 5 / 15 / 1 | [+1, +12] |
| Empty history | 18/29 | 7 vs 7 | 3 / 12 / 3 | [−5, +7] |

The primary comparison has nine common pairs with distinct displayed drafts. Thirteen assigned pairs are identical after emphasis masking. The 20 letters with at least one applicable non-bold preference give 11 common joint outcomes, four passes per arm and assigned net bounds of [−6, +4]. Primary gains occurred in two profiles. The assigned primary completion difference is [+1, +2]. The grounding difference is [−5, +6]. The frozen model-only diagnostic does not meet the promotion rule: common coverage falls below 24, the joint lower bounds cross zero, fewer than three profiles gain, and grounding does not meet the protection bound.

The two instances agree on 488/492 non-bold judgments and 112/116 completion judgments. For grounding they agree on 91/116, disagree on three, and at least one instance marks 22 as unclear. Neither instance assigns a definite disagreement within the 13 repeated primary pairs. Individually the readers find 8 vs 8 and 9 vs 7 joint passes against the three-expression rule, each on 24 common letters. Their assigned bounds both include zero.

A post-settlement diagnostic localizes the unresolved joint outcomes in the nonidentical primary pairs. Nine drafts are held unresolved by grounding alone, five selected and four three-expression. One additional three-expression draft has unresolved grounding and preference fields. These ten drafts are the remaining unknown absolute outcomes in seven distinct primary pairs. This localization neither adjudicates them nor changes the paired results.

We then held known judgments and all preference and completion fields fixed and enumerated binary completions of the 12 remaining primary grounding groups (11 distinct drafts and one group shared by the two arms). Resolving these groups could bring jointly known letters to 27–28 and gains to as many as four profiles. Of the 4,096 logical assignments, 656 would meet every frozen numerical threshold. These are feasible completions of unknown fields, with no probability or evidence assigned to any completion. The zero-call check shows that source-grounded review of this limited set could change the decision. It supplies no new pass. [Conditional bounds](GROUNDING_FRONTIER.json) · [Enumeration](grounding_frontier.py)

### Source-anchored follow-up

The project-side reviewer checked all 12 unknown grounding groups in masked drafts, using the exact same task, facts and retained history. The procedure checked 21 draft spans against corresponding original source spans. Three drafts had sufficient grounding for this sensitivity analysis; nine remained unclear. The reviewer was aware of the prior experiment and aggregate results. Exact span matches verify the presence of evidence, while the semantic judgments remain project-side judgments. There were no new model calls or independent reviewers.

The unresolved material included conflicting medication snapshots, a later work transition with no updated salary, a planned placement followed by adoption-related activity without a reconciled placement status, and implications of medical history for present coursework. These are distinct missing-context problems, and the review found no definite common error across profiles. The three supported drafts account for directly documented details or a request that does not assert a completed action.

Applying only the three supported judgments as a separate sensitivity calculation changes the joint comparison from 20 common letters (7 vs 6) to 21 (8 vs 7). The all-letter joint net range is [−4, +4] and the grounding difference is [−4, +4]. The remaining nine unknown grounding groups admit 512 logical assignments; 32 meet all numerical conditions. Neither the narrow bounds nor the 32 assignments constitute additional verified passes. The original model consensus and thresholds stay frozen. The result does not justify a writer rule or support a claim of gains beyond the three-expression control. [Anonymous source-audit summary](GROUNDING_ANCHORS.json) · [Masked inputs and source-span validator](grounding_anchor_audit.py)

## Research consequence

The two model readings support a selected-exposure advantage over full history on the joint development outcome. That comparison has a positive joint lower bound even with unresolved cases. The result does not establish an advantage over the stronger three-expression rule or over empty history. It also does not establish factual-grounding non-regression. The original frozen method, human-review protocol, native grades and manuscript conclusions remain in force. Human assessment or another independent, grounded evaluation would be needed to promote the stronger claim.

[Frozen analysis](PROTOCOL.md) · [Aggregate outputs](MODEL_RESULT.json) · [Offline validation and settlement](model_blind_readout.py). Individual verdicts, source material and the custodian key remain private. The two instances share the same evaluator model, and the letters were previously exposed in development.
