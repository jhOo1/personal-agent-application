# Who said no?

A person may reject every option in a category although an earlier assistant keeps suggesting alternatives. Does the evidence reader confuse the proposals with the user's preferences?

Freeze the [second shared-choice read](JOINT.md). Of 29 screened positions, 13 were joint decisions without evidence for the other person's preferences. Three had identifiable multi-turn records. These are three implicit profiles of one advice question. The remaining assignments retain the original decisions and responses.

Compare a separate refusal check on the entire conversation against the identical check on user turns alone. Both get the same decision, speaker budget of one history read, system instruction and writer. Remove assistant utterances only in unambiguous alternating transcripts. Keep source IDs and the complete original record in the writer input. The initial determination of who shares the decision is fixed. Invalid extractions retain the original restriction decision. Reuse the paired writer and its grade for identical inputs.

Inspect changes in underuse, severity, roles and whole-answer accuracy on the three profiles and in the resulting 600-profile panel. Lower underuse with no loss in roles or exact answers and no rise in severity would support testing the speaker filter on additional questions. A tie provides no support for the filter. These three profiles cannot establish an effect across questions.

[Runner](speaker_run.py) takes `ROOT OUT ASSETS`, then `--live` and `--replay --save FILE`. Execution hash `eab95916fb35622721bd2973a92ed48b7266d9f33ec80c82cd2a6c190e0f15fd`. Assignment hash `fbe7e71864d7a1fc469fa04124fdbc2725a229315de08c1e10ab342679aece5b`.

## Result

All three assignments replayed. The user-only reader returned one invalid extraction, which retained the original restriction decision. The other two readings chose identical source sets on one history and differed by one source on the other.

| Evidence for the refusal check | Correct roles /16 | Exact /3 | Severity sum | Underuse sum |
| --- | ---: | ---: | ---: | ---: |
| Previous joint read | 11 | 1 | 7 | 4 |
| Full dialogue | 9 | 1 | 6 | 0 |
| User turns | 10 | 0 | 8 | 2 |

The user-only filter failed the test. Keeping the dialogue restored use of personal constraints at the cost of role accuracy relative to the earlier joint read. The next decision should preserve the conversational context when checking what a user declined. No change to the candidate.

Verify the [source sets and grades](speaker.json) and [panel substitutions](speaker_stats.json) with `python -I -B speaker_results.py`.
