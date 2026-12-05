# Which common answers recur?

On the original 15 gain pairs, the first writer draw supplied 11 common answers. An independent second KEEP draw supplied six. In each case, the same answer must receive full Match under both histories and both Qwen templates. Six pairs passed on both draws, five passed on the first draw only, none passed only on the second, and four failed on both. The six repeated pairs cover five distinct source groups. Each draw can produce different text; only reuse across histories within a draw requires identical text.

On the second draw, six answers (pair-weighted) passed on both sides, three passed only on the applicable side, two passed only on the ignore side, and four passed on neither side. Thus just testing the original history would overcount repeatable common solutions. The 15 pairs contain 12 distinct applicable assignments; each repeated answer can appear in multiple pairs. All twelve fresh EMPTY answers failed on their applicable side, precluding dual-history success for these draws. None needed an additional ignore grade for that determination.

Twenty-six new Qwen grading calls completed successfully for 30 logical cross grades, with 86,700 reported tokens, zero new writers and no retries. This analysis uses previously exposed tasks selected on first-draw KEEP gains. It verifies examples of repeated discovery under these rubrics, not a population rate, task-quality judgment, or independent benchmark result.

[Registration](REPEAT_TRANSFER_PROTOCOL.md) · [Paired scores and transitions](REPEAT_TRANSFER_RESULTS.json) · [Previous independent writer draws](GAIN_REPEAT_READOUT.md)

### How much comes from counting several partners of one answer?

The 15 enrolled pairs reuse 12 applicable-history assignments across ten source groups. For the assignment-level count, an answer must pass under its applicable history and every enrolled ignore-history partner, under both templates. On the first draw 9/12 assignments meet this criterion. Six of twelve meet it on both draws. One first-draw answer accounts for three successful pairs and repeats on none of them. All six repeated pairs come from distinct applicable assignments.

Seven of ten source groups have a first-draw witness. On both draws five groups have at least one witness, while four groups have a witness for every enrolled pair. The mixed group contains two applicable assignments for the same ignore partner; only one repeats. These are different ways to count the same selected gains. Neither the pair count nor the group count estimates prevalence across the benchmark.

[First-draw assignments and partners](GAIN_TRANSFER_RESULTS.json) · [Second-draw scores in identical row order](REPEAT_TRANSFER_RESULTS.json) · [Row construction](repeat_transfer.py)

### How much of the repeat can be explained by copying or by a prose use instruction?

All twelve enrolled applicable assignments produced a different delivered text on the second KEEP draw and a different text on the second EMPTY draw. We checked the actual requests against their stored digests and aligned the original deliveries by service and exact request. Within each repeat comparison the model settings, system message, current task and task-only plan matched. The KEEP packet supplied selected original history and structured use data; EMPTY cleared both. Seven KEEP packets also supplied free-text expression guidance, while five had none.

On the repeat, four of the seven assignments with an expression note passed for their own history and every enrolled partner. Two of the five assignments without an expression note also passed that test. These two observations rule out an explanation requiring free-text expression guidance for every repeated witness. Other structured signals, including the open gate, source IDs and preference ranks, still changed alongside the history. The note was endogenous to each task; the 4/7 and 2/5 rates do not estimate its effect. Two draws per enrolled condition cannot estimate the relative probability of success precisely. The enrollment itself was conditional on first-draw gains.

[Counts](REPEAT_PACKET_COMPONENTS.json) · [Read-only reproduction using restored development receipts](repeat_packet_components.py)

### Can archived alternatives separate the source text from its assigned use?

For the twelve repeat assignments we searched 3,502 physical request files in thirteen named exposed development runs. For a successful candidate we required the same recorded service configuration, model parameters, system message, current task, task plan, ordered history and every remaining parsed user field except `uses`. The search recovered all twelve original request bodies. No matching delivery removed the use payload entirely. Six assignments had a different nonempty payload. In four the expression instructions changed, in one the grounding IDs changed, and in one both changed. The Influence ranking stayed fixed in all six.

Four of the six had paired original and alternative request digests and valid grades in the archived writer-cross grid. On their own histories, Detailed Match was 23/23 for the original use assignment and 21/23 for the alternative; Figure 14 gave both 23/23. The twelve tasks were selected on first-draw success. Reusing the original configuration on that roster favors it by construction; these historical grades do not establish that its guidance improves deployment performance. The alternative answers have no partner-history score in this comparison. The two remaining assignments contribute no paired estimate. This search covers materialized requests in the named archives and need not recover every logical cache reference elsewhere.

[Exact scope and counts](FIXED_HISTORY_USE_CONTROLS.json) · [Receipt matching and score replay](find_fixed_history_controls.py)
