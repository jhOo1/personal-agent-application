# Strict beneficial use under two graders

On the ten assigned development roots, the archived Qwen ratings give QAMC nine strict passes and MemGate four. Paired by root, QAMC alone passed six, MemGate alone passed one, and both passed three. Every other rating was partial credit (2). Strict credit requires 3.

The same ten MemGate answers scored eight strict passes under the archived GPT-4.1 adaptation. Four answers moved from 2 to 3, two stayed at 2, and four stayed at 3. The replay verifies MemGate answer hashes and the full GPT grading requests against the saved records.

The original scan covered 19 development grading databases. Tracing the separate external comparison to its actual scoring directory (`external_gpt41_candidate_v1/Judge`) recovered four exact QAMC grading requests in a twentieth database. The grader passed QAMC on all four and MemGate on three of the same four. The other six QAMC grades remain unknown. Across all ten roots, QAMC can therefore have four to ten strict passes against MemGate's eight, giving a difference of −4 to +2. These are logical bounds, not observed effects or uncertainty intervals. Even a perfect QAMC score could recover at most two additional passes under this grader. The five-pass advantage belongs specifically to the Qwen adaptation on these development answers.

Reproduce from the restored research archive with `bash persist_utility_grader_overlap.sh`. The [aggregate](PERSIST_UTILITY_GRADER_OVERLAP.json) requires no private records to read. This audit used saved answers and grades and made zero model calls.
