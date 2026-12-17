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
  its published local weights and threshold.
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

Each method has one generation and two grading stages. The shared rate limiter,
private run lock, request journals, input fingerprints and PAUSE switch are the
same as in the terminal-writer experiment. An incomplete stage blocks downstream
scoring. Each completed item has a trace of stage, slot, request and answer
hashes and a historical reuse flag. Keep these private.
