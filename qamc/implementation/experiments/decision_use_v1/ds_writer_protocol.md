# RPEval frozen-controller writer transfer

The comparison changes the terminal writer to DeepSeek Flash for QAMC light and Des2Gen. Both retain their original Qwen decisions. It measures writer transfer with the controller fixed. The QAMC general path contributes 52 presentations, one-record light rewriting contributes 42 and the original final packet covers 506. Des2Gen uses the two archived and two subsequently completed splits from the same pinned reconstruction.

## Scope and checks

All four release splits contribute 150 presentations each, covering 185 questions and 1,906 preference positions. Each method receives one independently assigned write per presentation, with its original prompt, temperature and cap. Identical prompts on different presentations retain separate draw identities. The frozen Qwen reference has 474 exact answers for QAMC light and 392 for Des2Gen. Before dispatch, reconstruct each write from the original receipts, verify the original answer hash and check the roster. The read-only check finds 979 distinct terminal requests for 1,200 assigned writes. The roster fingerprint is `0642b7f619a4a4e0c65f17f18f64388dfdc30d483db3bd652c4978a3ca93b107`.

Grade the same completed outputs with Qwen3.8-Flash and GLM-5.3-Flash using the existing single and multi rubrics. Each grader sees the assigned response and the reference required by that rubric. Identical grading requests reuse the same receipt. Retain first valid fields, keep failures visible and use the original recovery policy for truncated grades. Whole-answer accuracy is primary. Also report position accuracy, severity and underuse. Intervals jointly resample all presentations of each question with 10,000 draws and seed 20261215.

## Run and resume

From the repository checkout in PowerShell, supply the original private run tree. It holds the pinned release, rubric, libraries, tokenizer cache, all historical journals and the archived Des2Gen ZIP. These remain outside Git.

~~~powershell
$private = (Resolve-Path ../qamc-private-runs).Path
Set-Location qamc/implementation/experiments/decision_use_v1
python -B ds_writer_inputs.py $private
python -B ds_writer_run.py $private
~~~

Both commands above are offline. Only run the next command when the common queue is available and the run has been authorized. Use the same command to resume. It first checks completed outputs and skips valid receipts. All stages use one client with four independent slots, 18 starts per minute and at most 15 concurrent requests per slot. The shared worker limit is 48. Backoff and the previous run's rate window apply. The three stages use separate `ds-writer-fixed-rpeval-v1-*` directories under the private `decision_use_v1/trial` directory and its existing lock. A pause marker in that directory blocks new work. Preserve all receipts and manifests.

~~~powershell
python -B -u ds_writer_run.py $private --live
~~~

After a service interruption append `--ramp` to the live command. It admits a
single pending assignment first and increases concurrency after successful
completions. Exhausted transport errors pause the stage. Preserve the same
run tree for a later resume.

After the Qwen stage, both writers can be compared under the primary grader
without occupying the live queue. This export has explicit writer and judge
labels with rows ordered as below. Instead of two judges, row entries 3 and
4 contain the original Qwen writer pair and the DeepSeek writer pair.

~~~powershell
python -B ds_writer_run.py $private --replay --main-only --save ds_writer_main_scores.json
python -I -B -S ds_writer_replay.py ds_writer_main_scores.json
~~~

After all three stages finish, reconstruct and verify results offline. The numeric export contains one row per presentation ordered by the four release splits (explicit multi, explicit single, implicit multi, implicit single), then release index. The first two entries are the anonymous question cluster and position count. Each subsequent entry gives Des2Gen and QAMC scores for one judge, in Qwen then GLM order. Each score vector contains Micro hits, Macro pass, overall severity, FB, UPB, RII, LF and VG.

~~~powershell
python -B ds_writer_run.py $private --replay --save ds_writer_scores.json
python -I -B -S ds_writer_replay.py ds_writer_scores.json
~~~

## Separate original-writer audit

The optional `--original-glm` mode uses the original 1,200 Qwen responses. It verifies 94 earlier QAMC GLM scores by exact replay and identifies 506 missing QAMC plus 600 missing Des2Gen scores. The offline check above never sends requests. Only on separate authorization, with the queue idle, run the following commands in sequence. The separate export has a single GLM score pair per row.

~~~powershell
python -B -u ds_writer_run.py $private --original-glm --live
python -B ds_writer_run.py $private --original-glm --replay --save ds_writer_original_glm.json
python -I -B -S ds_writer_replay.py ds_writer_original_glm.json
python -B ds_writer_pair.py $private ds_writer_original_glm.json ds_writer_qwen_scores.json
python -I -B -S ds_writer_replay.py ds_writer_qwen_scores.json
~~~

The last two commands reconstruct the original Qwen grades and pair them with GLM.
The Qwen and DeepSeek writer exports have identical presentation order, question
identifiers, position counts, arm order and grader axes. All four cells hold
the selection decisions fixed. Both numerical files require only the standard
library replay script. The original answers and private journals stay local.
