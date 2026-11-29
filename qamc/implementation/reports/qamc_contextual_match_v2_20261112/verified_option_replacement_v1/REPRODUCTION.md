# Reproducibility

Run `python3 summarize.py` in the public archive to recompute the common-pair results and check that every accepted rejection is absent from the program's rendered option IDs. The published rows hold option indices and receipt hashes. Raw proposals and compiled answers remain in the private archive.

In the original research checkout, recover the [pinned Figure 14 TeX asset](../rpeval_figure14_judge_v1/PROTOCOL.md) and use `./run.sh freeze ASSET_PATH` before any dispatch. `./run.sh run ASSET_PATH` verifies that identity and executes the paid stage. `./run.sh report` is read-only and reconciles grades with the physical request ledger. It does not require the external TeX asset.

Raw Qwen candidate generation, shared rank-and-constraint judgments and all four grading stages are retained in the private run directory of the same name. Use the private `ANSWERS.json` to see actual delivered text. The renderer's final feedback is tested on end answers, and literal evidence checks do not certify semantic entailment. Both methods share two model calls per source at deployment. Grading calls are evaluation costs.
