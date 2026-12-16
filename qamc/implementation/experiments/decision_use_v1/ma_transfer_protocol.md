# MemAdapter writer transfer on RPEval

Use 600 release presentations in 185 question clusters with 1,906 positions. The roster, references and public histories come from the four verified splits in `des2gen_remaining.cases`. The generation path accepts only the public view. The bridge loads the three author prompts and validators from MemAdapter commit `6b517dc90d4c7e0ebc4d2305684d45051f792cc9`. Use the pinned `adapter_writer` from `rpeval_gap_replay/run.py` with the public view supplied directly for all four splits.

Replay the 150 implicit multiple-preference records from `receipts-memadapter-implicit-150-dec13.zip`. Check the release index, reference, model, original wire, response hash, request trace and all eight scores. These records contribute the original Qwen answers and Qwen grades (599 correct positions, 68 exact answers). The other 450 presentations require new Qwen controllers and answers. Anonymous aggregates do not supply reference bindings or writer inputs.

Both writers receive the same terminal wire produced by Qwen induction and reflection. Use temperature zero and caps of 24,576, 16,384 and 24,576 tokens in order, with truncation recovery at 32,768. Retain the original two structural attempts in the first two stages. Each presentation has its own final draw. The 450 new presentations have 448 distinct query-blind induction requests. Identical induction requests share their original response at each attempt. Grade with the existing single-record and Figure 14 rubrics. Exact matches of reference and response reuse archived Qwen judgments where available. Each judge shares identical scoring requests across writers.

The planned first-pass volume is 4,198 calls before additional deduplication, truncation recovery, retries and grade clarifications. This comprises 448 inductions, 450 reflections, 450 Qwen answers, 600 DeepSeek answers, 1,050 Qwen scores and 1,200 GLM scores.

## Offline preflight

Run from the repository root in PowerShell. Both commands work without a provider.

~~~powershell
$private = (Resolve-Path ../qamc-private-runs).Path
Set-Location qamc/implementation/experiments/decision_use_v1
python -B ma_transfer_inputs.py $private
python -B ma_transfer_run.py $private
~~~

The input lock is `980f8ad2a8181fa9d0c12ac311e16222645d3e175690146be1c628a26000a6a5`. The first queue manifest has digest `d8a2842fbf85c3659b93ab5cbf85d3e4a0d50fb0e33bf875af888f3f40adfebc`.

## Dispatch and resume

Run the next command only while assigned the shared queue. The existing client uses four slots with 18 starts per minute and up to 15 concurrent requests per slot, subject to 48 workers, previous rate windows and service backoff. The same client serves all stages.

~~~powershell
python -B -u ma_transfer_run.py $private --live
~~~

The private run directory is `$private/decision_use_v1/trial`. Stages acquire `run.lock` there and respect the shared `PAUSE` marker. Preserve `work/calls` and all four `ma-transfer-rpeval-v1-*` directories. Suffixes are `qwen`, `ds`, `judge-qwen3.8-flash-next` and `judge-glm-5.3-flash`. Repeat the live command to resume. Completed records require matching policy and input hashes. Partial work is recovered by exact slot and wire from the shared journal.

## Offline verification and export

~~~powershell
python -B -u ma_transfer_run.py $private --replay --save ma_transfer_scores.json
~~~

Replay reconstructs the original requests and validates receipts before writing any scores. The export follows `sorted(panel)` from `ds_writer_inputs.prepare`. Each row is `[question_cluster, position_count, [Qwen_Qwen, Qwen_GLM, DeepSeek_Qwen, DeepSeek_GLM]]`, with writer listed first. Every vector contains Micro hits, Macro pass, Judge, FB, UPB, RII, LF and VG. Raw prompts, responses and receipts stay private.
