# RPEval full reference comparison

Use the 600 aligned release presentations of 185 questions throughout.
The controller and method-specific preparatory calls stay on Qwen.
Each of the five policies uses Qwen3.8-Flash and DeepSeek Flash as its
final writer. Qwen3.8-Flash and GLM-5.3-Flash judge each completed answer.
The primary outcome is success on every preference in a presentation.
Other outcomes include position accuracy, severity and underuse. Report
all writer and grader combinations. Paired question bootstrap intervals
use 10,000 draws. For the 16 comparisons of whole-answer accuracy with
QAMC light use exact two-sided sign flips of all responses to one question
together, with Holm correction across the 16 comparisons. The shared
questions and outputs are not four independent datasets.

The QAMC and Des2Gen protocol is in ds_writer_protocol.md. The MemAdapter
bridge is described in ma_transfer_protocol.md. RP-Reasoner and MemGate
use the local release implementation. Reconstruct the prior and likelihood
votes in the original order, reusing only exact identified receipts.
For missing private actor bindings use the original unanchored generation
path and the preserved writer template. MemGate applies the local weights
and filters the original input. These are new runs with frozen controls.
Do not match anonymous outputs by their row numbers.

Use the same private run root as the two writer protocol. Run one live
process at a time across all four service slots. The RP and gate commands
are python -B rp_gate_run.py PRIVATE --live and python -B rp_gate_run.py
PRIVATE --replay --save. The two output files are rp_gate_rp.json and
rp_gate_memgate.json. The combined replay expects the identical release
order and question clusters across all arms. Run python -I -B -S
two_writer_report.py --assemble ds_writer_qwen_scores.json
ds_writer_scores.json rp_gate_rp.json ma_transfer_scores.json
rp_gate_memgate.json, then omit --assemble and its arguments to replay
from two_writer_scores.json alone.

## Completed comparison

Whole-answer passes out of 600, with 1,906 preference positions in each cell.
Each row reuses the same question groups. The margin is QAMC minus the best
external baseline by whole-answer accuracy in that row, in percentage points.

| Writer | Grader | RP-Reasoner | Des2Gen | MemAdapter | MemGate | QAMC | Margin |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen | Qwen | 334 | 392 | 402 | 301 | 474 | 12.00 |
| DeepSeek | Qwen | 351 | 408 | 410 | 315 | 466 | 9.33 |
| Qwen | GLM | 338 | 409 | 405 | 323 | 479 | 11.67 |
| DeepSeek | GLM | 361 | 416 | 434 | 316 | 477 | 7.17 |

All 6,000 Qwen grades match the primary export position by position.
The largest Holm-adjusted p-value over 16 paired comparisons is 0.01903.
The smallest lead is 43 passes (106 gains, 63 losses), with a paired
question-bootstrap 95% interval of 1.42 to 12.82 points.
