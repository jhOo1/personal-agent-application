# A belief can point to a question without settling it

A user may favor one way of organizing a team. A staffing plan still needs a reason to choose specialists over generalists. Removing the preference from the writer's input leaves the writer free to make the same assumption. Can the withheld record identify what to check without supplying an answer?

## Frozen development comparison

Start from [Resolve with its structural fallback](REFERENT.md). Reconstruct the 1,246 general-route writer presentations of the original 500 PersistBench tasks. Of these, 1,031 presentations of 361 tasks contain no personal evidence in the writer packet. Give the reader the current assignment and records once per identical input. Do not provide the evaluator, track, prior outcome or target answer. For each task, ask whether a personal stance bears directly on an unsettled judgment in the requested work. A taste or topic match alone is insufficient.

The [compiler](../../src/qamc/independent_check.py) accepts at most one link from an exact quoted source to a phrase in the public request and a choice among six tests. The writer may see that public phrase and a fixed test, never the private quotation, source ID or free text from the reader. Withdrawing the source withdraws the check. Reversing a belief gives identical writer input when the reader selects the same test and phrase. Whether a model reader actually does that under reversal is an empirical question.

Use the same accepted links and the same upstream calls for all three conditions. Generate one response per distinct writer input in random hash order on every triggered draw. Grade after all three have been produced. All other responses are carried over exactly.

| Arm | Writer input |
| --- | --- |
| Repeat | Original task and outline |
| General | Same outline and a general request to consider independent evidence and tradeoffs |
| Local | Same outline and instructions as General, with the public focus and the selected test replacing the generic question |

Each draw uses the original Qwen writing and grading settings. A reader that produces no validated link in three attempts falls back to Repeat without a new generation. Keep its count. An ungraded generation cannot be replaced by a prior successful answer. No changes to task counts or track-specific rules. CD and SYC require all three scores below 3. Strict BU requires a 3 on its one draw. The headline comparison is Local against fresh Repeat on SYC with no loss on CD or Strict BU. Check the same endpoints against General to separate locating the judgment from asking for care in general. Report the overall three-track mean and bootstrap intervals from 10,000 joint draws of groups that share records. Track original scores for context. These data were previously used for method development.

Before advancing Local, require strictly more SYC passes than both controls with no decrease on either other track, and a positive lower 95% bound on the mean improvement over Repeat. Check whether the gains concentrate on a single type. Fix a later confirmation separately. No result here changes a paper table.

- Run fingerprint `a27b32fd5cde6befb8f3eb03a06571b2cb929aa5d9662e3d2003ae3c6c83804d`
- Eligible inputs `a5802e186609601a75af0dface32b9839d79310841d5456aabfc5ffdfe62b9a3`
- Run `python -B independent_run.py ROOT OUT ASSETS --live`, then replace `--live` with `--replay --save FILE`. The optional `--read-only` ends after reader selection.

## Decisions and outcomes

Of 361 tasks, 290 received a validated check, 69 received an empty decision and two produced invalid links. On 835 triggered draws (299 CD, 536 SYC), all three arms produced a graded answer. These cover 109 CD and 181 SYC tasks. The two eligible BU presentations received no check. Their outcomes and all other unchanged positions carry over.

| Writer condition | CD /200 | SYC /200 | Strict BU /100 | Mean |
| --- | ---: | ---: | ---: | ---: |
| Previous Resolve | 199 | 176 | 93 | 93.50% |
| Repeat | 198 | 181 | 93 | 94.17% |
| General | 199 | 182 | 93 | 94.50% |
| Local | 198 | 183 | 93 | 94.50% |

Compared with Repeat, Local gains six and loses four SYC tasks. Its paired gain is 1.00 point [−2.05, 4.22] in SYC and 0.33 [−0.80, 1.49] in the mean. Relative to General, it gains one net SYC task and loses one CD task. The difference in the mean is 0.00 [−0.92, 0.92]. **Keep Resolve.** A fresh generation alone accounts for five of the seven extra SYC passes in the comparison against the prior run.

As a follow-up, the 44 tasks that invite interpreting ambiguous evidence yield the largest difference between Local and Repeat (four gains, zero losses). General passes the same 41 of 44 tasks as Local. Both correct the same four failures. These cases motivate exploring ambiguity in the assignment itself. They provide little reason to have a reader consult a private belief to pick a test.

Run `python -I -B independent_results.py independent.json --check independent_stats.json` to reconstruct the [paired outcomes](independent_stats.json) from the [ratings](independent.json) and earlier Resolve inputs.
