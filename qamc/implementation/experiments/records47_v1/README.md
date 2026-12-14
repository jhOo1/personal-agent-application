# Records on the 47 mixed RPEval profiles

This is a follow-up on the fixed [mixed-profile comparison](../mixed_prior_v1/PROTOCOL.md). The question is whether the linked instructions help once the selected records reach the controlled writer. [Completion on the eight new writer inputs](RESULTS.md) is reported separately from the original replay.

## Population and scope

Use the 150 explicit multi-preference rows from RPEval revision `0f8bce80a03e6b86426485264b14ae7de49cc8f9`. The original [roster](../linked_withdrawal_v1/run.py) sorts zero-based release indices by the SHA-256 digest of the compact UTF-8 JSON array `["link-v1",i]`. Keep the first row per distinct question that contains both an Ignore label and at least one Support or Drive label. This yields 47 questions with 283 positions, split into 17 AB, 16 AC and 14 ABC profiles. Labels determine this diagnostic sample and the reference for grading. They never enter a generation request.

All 47 questions were previously studied. Restrict conclusions to this explicit, mixed, one-profile-per-question panel. The separate 600-row component evaluation uses the integrated generation routes and a different request journal. No binding of these answers to its anonymous rows is assumed.

## Reproduce offline

Run from this directory in the implementation checkout with Python 3.11. `PRIVATE` contains `receipts-ce3560c2.zip` and `followup-6cee08e5.zip`. The program checks both archive fingerprints, the original explicit multi-preference file and the public and archived versions of `mixed47.json` / `full.json`. The controller, prompts and parser come from the repository. The existing [offline adapter](../linked_prior_v1/freeze.py) uses UTF-8 byte length as a conservative bound for transport capacity.

```text
python -B -X utf8 replay.py PRIVATE
python -B -X utf8 replay.py PRIVATE --manifest
python -B -X utf8 test_replay.py --private PRIVATE -v
```

The first command prints aggregate counts. The second prints the verified [pending roster](pending.json). The last runs synthetic and receipt-level checks. Omitting `--private PRIVATE` runs the synthetic checks alone. None of these commands creates a client, dispatches requests or writes a receipt.

## Exact reuse

1. Recover the original route and terminal evidence from the first receipt tree. Match the released question, prior ranks, original answer, plan and ordered sources. Preserve the shared null plan on one question. Native empty routes yield no records and native open routes yield all original records without uses.
2. Rebuild the four original controlled requests using [the same writer function](../profile_switch_v1/evaluate.py). Full supplies all records, Drive supplies the prior's Drive-first records and Broad supplies its Drive- or Support-first records. Compiled supplies the terminal records and uses. Construct Records by changing only the uses to `{}`. All five have the same question, plan, system message and generation settings within a question.
3. Check both the original wire digest and the transport request digest. The latter replaces `qwen3.8-flash` by `qwen3.8-flash-next` and removes the two stream options. The writer uses temperature 0 and 8,192 maximum output tokens. The receipt name is the SHA-256 of compact UTF-8 JSON `[args,attempt]` in original key order. Search only the original and mixed follow-up journals. Take the first nonempty answer at attempt 0 or 1. Every pending input must have neither receipt.
4. Recreate the Figure 14 requests from the exact answer and the same release reference. Qwen (`qwen3.8-flash-next`) and GLM (`glm-5.3-flash`) grade separately at temperature 0 with a ceiling of 16,384 output tokens. For each reused Records row, match a historical arm on both writer digests, answer digest, visible positions, both grader request digests and parsed scores. Coinciding labels or equal final scores alone cannot establish reuse.

Records shares inputs with Compiled on 26 questions and with Prior Drive on 28. Seventeen match both. Two more match other archived controls, yielding 39 complete Records rows. The eight outstanding requests cover 57 positions. If every draft is delivered and produces distinct unused grader requests, completion needs eight writer requests and sixteen grading requests before transport retries. Check exact grading keys again after generation.

## Results before completion

Micro counts matching preference positions. Macro counts whole profiles with every position correct. Compare methods on the same row set within a panel.

| Panel | Input | Qwen Micro | Qwen Macro | GLM Micro | GLM Macro |
| --- | --- | ---: | ---: | ---: | ---: |
| Original 47 | Prior Drive | 268/283 | 34/47 | 273/283 | 41/47 |
| Original 47 | Compiled | 247/283 | 27/47 | 250/283 | 29/47 |
| Matched 39 | Prior Drive | 213/226 | 28/39 | 221/226 | 35/39 |
| Matched 39 | Compiled | 201/226 | 25/39 | 205/226 | 28/39 |
| Matched 39 | Records | 204/226 | 25/39 | 207/226 | 29/39 |

The 39 matched cases are selected by input reuse. They cannot stand in for the eight new inputs. Among those eight, Compiled already has two Qwen and one GLM whole-profile hits. Across all 47, the exact bounds on **Compiled minus Records** in whole-profile hits are **[−6, +2]** for Qwen and **[−8, 0]** for GLM. These are deterministic missing-outcome bounds.

## Python interface for independent collection

- `archive, rows, jobs = replay.prepare(Path(PRIVATE))` returns the read-only archive, anonymous rows keyed by zero-based original release index and the eight normalized writer arguments keyed by that same index. The registration checks `input` against the original wire and `request` against the transport arguments. Keep the archive, jobs and all text outside Git.
- `replay.grading(archive, i, answer)` returns one normalized request per grader. Check `archive.lookup(args)` before requesting a grade. Store new receipts separately. Keep the first nonempty delivery even when its score is low or unparseable.
- `replay.parse_grade(archive, i, reply)` returns `[Micro, Macro]` as an integer hit count from 0 to the row width and a binary whole-profile hit. Missing or unparseable replies yield `None`. Track these separately. Retain all 47 assignments and follow the original panel's failure and coverage rules.
