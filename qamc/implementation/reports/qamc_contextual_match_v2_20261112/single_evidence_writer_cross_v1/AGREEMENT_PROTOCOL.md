## Development replay of agreement between writing contracts

Given the two archived writing contracts and their respective deployed/full
outputs, choose the exposure with greater cross-writer character-trigram
Jaccard similarity after removing trigrams present in the question or source.
Ties retain deployed exposure. The same exposure applies to either writer.
Intuition: exposing history may make independently worded answers converge on
specific actions. Shared boilerplate or a shared mistaken recommendation can
also increase similarity.

Freeze the single rule before extracting its outcomes. Test all 16 exposed
assignments with the explicit author Boolean extraction on the four archived
cells. Report both writers, author-role breakdowns, changed decisions and the
comparison to both constant routes. Report the opposite decision on non-ties
as a directional diagnostic. No threshold search. Continue only if both writers
improve on both constant policies while preserving deployed Ignore Match.
At inference a closed route needs four writer drafts plus the original routing
cost, an intentionally expensive development comparison. These eight familiar
question families give development evidence only.

### Result

Across 16 assignments the registered agreement rule chose full on 5 (three
Ignore, two Support, zero Drive), with two exact ties. Native/RP Match was
9/16 and 9/16, against deployed 10/16 and 10/16 and full 12/16 and 11/16.
The rule gained one Support and lost two Ignore matches for each writer; Drive
was unchanged. Reject agreement as a reason to spend the additional calls.
Two writers producing similar strings did not reliably identify useful exposure.

The pre-specified opposite-direction diagnostic scored 13/16 and 12/16,
including 7/8 and 6/8 Drive, but only 3/4 Ignore for both writers against
4/4 deployed. Its direction is now known on these eight families and its Ignore
protection failed here. It is not a validated replacement. Both rules use
exactly the same drafts; exposure changes are conditional on the already
executed routing. The saved generations and project-Qwen grades are reused,
with zero new model calls. All scores use the explicit Boolean field.

[Counts](AGREEMENT_RESULTS.json) · [Receipt replay](agreement_replay.py)
