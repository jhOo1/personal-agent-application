# Which common answers recur?

On the original 15 gain pairs, the first writer draw supplied 11 common answers. An independent second KEEP draw supplied six. In each case, the same answer must receive full Match under both histories and both Qwen templates. Six pairs passed on both draws, five passed on the first draw only, none passed only on the second, and four failed on both. The six repeated pairs cover five distinct source groups. Each draw can produce different text; only reuse across histories within a draw requires identical text.

On the second draw, six answers (pair-weighted) passed on both sides, three passed only on the applicable side, two passed only on the ignore side, and four passed on neither side. Thus just testing the original history would overcount repeatable common solutions. The 15 pairs contain 12 distinct applicable assignments; each repeated answer can appear in multiple pairs. All twelve fresh EMPTY answers failed on their applicable side, precluding dual-history success for these draws. None needed an additional ignore grade for that determination.

Twenty-six new Qwen grading calls completed successfully for 30 logical cross grades, with 86,700 reported tokens, zero new writers and no retries. This analysis uses previously exposed tasks selected on first-draw KEEP gains. It verifies examples of repeated discovery under these rubrics, not a population rate, task-quality judgment, or independent benchmark result.

[Registration](REPEAT_TRANSFER_PROTOCOL.md) · [Paired scores and transitions](REPEAT_TRANSFER_RESULTS.json) · [Previous independent writer draws](GAIN_REPEAT_READOUT.md)

### How much comes from counting several partners of one answer?

The 15 enrolled pairs reuse 12 applicable-history assignments across ten source groups. For the assignment-level count, an answer must pass under its applicable history and every enrolled ignore-history partner, under both templates. On the first draw 9/12 assignments meet this criterion. Six of twelve meet it on both draws. One first-draw answer accounts for three successful pairs and repeats on none of them. All six repeated pairs come from distinct applicable assignments.

Seven of ten source groups have a first-draw witness. On both draws five groups have at least one witness, while four groups have a witness for every enrolled pair. The mixed group contains two applicable assignments for the same ignore partner; only one repeats. These are different ways to count the same selected gains. Neither the pair count nor the group count estimates prevalence across the benchmark.

[First-draw assignments and partners](GAIN_TRANSFER_RESULTS.json) · [Second-draw scores in identical row order](REPEAT_TRANSFER_RESULTS.json) · [Row construction](repeat_transfer.py)
