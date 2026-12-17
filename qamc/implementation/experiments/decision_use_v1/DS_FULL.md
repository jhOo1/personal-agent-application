# RPEval with DeepSeek throughout generation

This is a separate arm from the writer-only experiment in TWO_WRITER.md. Use the
same 600 presentations, 185 question clusters and 1,906 preference positions.
No method receives labels or judge output during generation. The private
journal checks the provider model on every successful remote call. The model
field in a historical wire is a template. The active deployment is set when
the journal sends the request and is part of the cache key.

* QAMC runs the original routing and the light policy. DeepSeek supplies the
  rankings, planning, links, intermediate reasoning and writing wherever called.
  Single-record rewrites are selected from its own ranking and denial. The count
  is free to change. General requests use their own compiler.
* Des2Gen uses DeepSeek for selection and writing. MemAdapter uses DeepSeek for
  induction, reflection and generation. RP-Reasoner and MemGate share the
  DeepSeek prior and likelihood votes on identical requests. MemGate retains
  its published local weights and threshold. Before requesting either vote,
  the runner checks for a successful DeepSeek vote on the same presentation
  and exact RP input in the QAMC journal and validates it with the RP parser.
* After reconstructing the input from the new upstream calls, reuse a historical
  DeepSeek draw only for a matching presentation and exact request. The original
  RP and MemGate runs also shared identical terminal packets with QAMC.
  Match prior Qwen and GLM grades by the full grading request and deployment.
  Unmatched requests go to the same two graders using the existing rubrics.
  The paired analysis uses the same 10,000 question-level bootstrap draws and
  within-question sign flips as two_writer_report.py. Holm adjusts the eight
  new method comparisons. The difference from the writer-only run is descriptive.

Run from this directory with the private resources described in ds_writer_protocol.md.
Python 3.11 is required by the local MemGate dependencies. The first two commands
are offline. The third runs authorized requests, or resumes a stopped run. The
last two commands verify the saved answers and export only anonymous scores.

~~~powershell
$methods = @('QAMC','MemAdapter','Des2Gen','RP-Reasoner','MemGate')
python -B ds_full_check.py $private
python -B ds_full_run.py $private --methods @methods
python -B -u ds_full_run.py $private --live --methods @methods
python -B ds_full_run.py $private --replay --methods @methods --save $existingPrivateExportDirectory
python -B ds_full_report.py $existingPrivateExportDirectory --save ds_full_scores.json
~~~

Each method has one generation and two grading stages. The current live
worker pool has 60 workers, five independent keys, at most 12 requests in
flight per key and at most 20 starts per key per 61 seconds. The client
honors tighter service limits and temporarily backs off after throttling
or timeouts. Previous batches used 48 workers with a per-key cap of 15 and
18 starts per key. The fifth key uses the same user environment convention
as the others, in slot `USTC_API_KEY_5`. The private run lock, request journals, input fingerprints
and PAUSE switch match the terminal-writer experiment. An incomplete stage blocks downstream
scoring. Each completed item has a trace of stage, slot, request and answer
hashes and a historical reuse flag. Keep these private.

If the service repeatedly closes idle non-streaming requests, append
`--stream-ds` to the live command. The switch changes transport for new
DeepSeek calls only. Require an explicit finish reason, discard reasoning
chunks and retain the normal completion cap, deployment checks and rate limits.
The `--ramp` flag starts with a single pending call, gradually increases
admission on success and stops on a failed first call. Use `--prefill`
instead of `--live` to assemble fully cached generations offline. It never
marks a partially recovered answer complete or collects new provider calls.

## QAMC paired controller comparison

The offline reference replay reproduces the final writer inputs and answers
on all 600 Qwen presentations, including 42 light rewrites and 52 general cases.
The DeepSeek run uses 17 light rewrites and 52 general cases. It reuses 347
exact DeepSeek requests during synthesis, including drafts. Final answers
differ from the writer-only run on 254 presentations. Each grader evaluates
all 600 outputs. Run `python -B ds_full_report.py --qamc-only` to verify
the following counts and paired differences from anonymous scores.

| Grader | Upstream | Writer | Micro % | Macro % | Exact /600 | Single /300 | Multiple /300 | Severity | UPB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen | Qwen | Qwen | 89.24 | 79.00 | 474 | 259 | 215 | 1.04 | 0.48 |
| Qwen | Qwen | DeepSeek | 88.93 | 77.67 | 466 | 258 | 208 | 0.97 | 0.54 |
| Qwen | DeepSeek | DeepSeek | 89.51 | 76.17 | 457 | 229 | 228 | 1.07 | 0.70 |
| GLM | Qwen | Qwen | 89.45 | 79.83 | 479 | 270 | 209 | 0.76 | 0.40 |
| GLM | Qwen | DeepSeek | 89.56 | 79.50 | 477 | 266 | 211 | 0.69 | 0.42 |
| GLM | DeepSeek | DeepSeek | 90.29 | 77.50 | 465 | 239 | 226 | 0.78 | 0.57 |

At fixed DeepSeek writing, switching upstream generation from Qwen to
DeepSeek yields 39 gains and 48 losses under Qwen grading, a change of
−1.50 points (95% question bootstrap interval −5.18 to 1.91). GLM counts
38 gains and 50 losses, a change of −2.00 points (−5.69 to 1.53).
Both graders find higher per-preference accuracy with more whole-answer
passes on multi-preference inputs and fewer on single-preference inputs.

## Reading the change in the single-preference gate

Of the 42 single-preference rewrites selected by Qwen, eight are also selected
by DeepSeek. On three others DeepSeek already admits the record. In 31 cases
both place support first but DeepSeek places omission second, where Qwen
placed decisive use second. For these 31, whole-answer accuracy changes
from 27 to 9 passes under Qwen grading and from 28 to 8 under GLM grading.
DeepSeek also selects nine new rewrites. This breakdown describes which
decisions changed in the full run. It does not isolate the ranker from the
other generation stages.

## Candidate paper text

With DeepSeek Flash generating both upstream decisions and responses, QAMC
achieves 76.17% whole-answer accuracy under Qwen grading and 77.50% under
GLM grading. Relative to using DeepSeek only for writing, the full switch
gains 20 and 15 multi-preference answers, respectively, and loses 29 and 27
single-preference answers. Both graders record higher per-preference accuracy
after the switch.
