# RPEval judge identity correction

Receipt inspection after commit 0b9cc5d found that the fixed-writer trial inherited the GPT-4.1 model field in both Detailed and Figure 14 grading frames. Successful physical grade responses also report GPT-4.1. The writers used qwen3.8-flash. Sharing a service reference and rubric does not establish a shared grading model. Five earlier cold specialist completion/bypass answers likewise used GPT-4.1 grading frames. The existing dispatch implementation does not depend on these scores.

The KEEP/EMPTY position counts 188/144 and 171/111 are valid comparisons within the fresh GPT-4.1 adaptation on their stated common denominators. The previously reported 20 archived vs 2–3 fresh driving-pair comparison mixes grading models. Its drop cannot establish instability from generation. The joint-pair and aggregate tables in the earlier paper and companion include the scores as originally recorded. In particular the 114-pair trial carries unchanged tasks across arms. Treat the earlier published numbers as historical, not single-judge confirmation.

The repair assigns qwen3.8-flash to both existing rubric frames, preserves every other request field, and uses the exact 114 delivered independent answers and five cold completion/bypass answers. No additional answers are generated and neither missing writer is retried. The correction covers the original exposed roster only. [Grading entry](qwen_writer_rescore.py)

The corrected assessment is complete. Of 238 attempted Qwen grades, 237 delivered and one remains unresolved. The revised main finding and counts are in the [corrected readout](QWEN_WRITER_READOUT.md). The earlier interpretation of zero confirmed joint gains is withdrawn.
