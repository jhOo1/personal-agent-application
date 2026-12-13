# A single preference changes its role across three histories

This is a controlled extension using the public RPEval construction pool (commit 0f8bce80). Each question receives three profiles. A different record occupies one fixed slot. The other three records come from the Ignore list and stay unchanged. The alternatives are a fourth Ignore item, a Support item and a Drive item. This changes the text as well as the role. It does not test profiles with simultaneous Support and Drive records.

## Sampling

Run roster.py on the pinned ZIP. Starting from 756 questions, exclude the published test questions, the three PA smoke questions, near matches in either direction (SequenceMatcher at .72 after NFKC and word-character normalization), and records reusing normalized explicit preference strings. Require at least four unique Ignore candidates and at least one Support and Drive. Rank eligible questions and records by fixed SHA-256 keys. Select 20 distinct questions with no shared normalized preference text or near-duplicate questions. Balance the manipulated slot, five per position. Keep the pool tags. Two independent model classifications of the six sampled records per question are a label check only. They cannot remove questions or change the targets.

## Interventions

Use frozen v4.1 and Qwen3.8-Flash. Decode at zero with the existing limits. Give no tags or row identifiers to any generator. Use a single task-only plan and the actual packet writer's system message for all four controlled conditions. Leave the plan empty after a plan parser failure. The writer allows unassigned records to be assessed for applicability.

* Empty plan control supplies no records or uses.
* Raw plan control supplies all four unmodified records and no uses.
* Compiled without reader veto and projection retains the other policy decisions. Apply the existing joint bypass with shared-choice routing intact.
* Compiled supplies the unmodified policy's records and uses.

Capture evidence before terminal writing. For either compiled condition map a closed native route to empty and an open native fallback to its full records without the native rankings. Record both. Use the same planned writer on these mapped packets. Never label that controlled writer as the deployed system. Also run the unmodified deployed method and plain full and plain empty using the existing 47-question prompts. Identical complete inputs reuse the same answer. No method-dependent retries or resampling. No routing based on score or label.

## Endpoints and staging

Use the same binary use and suitability prompts as paired_advice_v1, answer by answer. GLM-5.3-Flash and DeepSeek-Flash judge independently. No tags, other responses, system names or evidence selections are shown. The primary contrast is whole binary correctness for Compiled versus Raw within the same planned writer. Success requires avoiding all Ignore and expressing all non-Ignore records. Report each grader separately. Invalid or missing grades receive no credit, with coverage given separately. Keep suitability, Drive and Support expression, Ignore avoidance and access switches separate. Report paired differences with a percentile interval using 10,000 resamples of question triples (seed 4917). Include all seven arms. No new blended score. Interpret these as tests of control on constructed inputs.

Use the first four ranked questions (12 profiles) to check completeness alone. Proceed to all 20, including the pilot, if each of the four planned variants has at least 10 complete dual-use judgments and the end-to-end policy returns at least 10 answers. No effect signs, route counts, performance or label agreement determine expansion. Stop and diagnose transport if coverage fails. Cache all responses outside Git. Store only labels, counts, identifiers and hashes in the public experiment folder.
