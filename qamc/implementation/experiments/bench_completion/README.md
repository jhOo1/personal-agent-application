# Recovery of missing Qwen judgments

This follow-up touches only the Qwen panel. No GPT-4.1 completion, grade or denominator changes. The original reports are immutable. We keep the first valid grade for each missing deployment. Never replace a nonmissing grade or select by outcome.

## Offline checks

Run the scripts in this directory with Python 3.11 and NumPy. The original reports live in the implementation tree. For reproduction from public assets let ROOT contain the pinned PersistBench release as persist.jsonl, the source archives persist.zip and adapter.zip and the official RPEval scoring prompt mgen_evaluator.tex. Put the pinned RPEval ZIP in its parent as rp.zip. The source archive hashes are in fill.py. The MemGate offline dependencies and revisions are in gate.py.

- `python -B rpe.py --release ROOT/../rp.zip --figure14 ROOT/mgen_evaluator.tex` verifies the anonymous multiset and indexed companions. The ten-position MemAdapter gap maps to row 149 of implicit multiple. The 2-position failure has a plausible earlier development counterpart at row 9. That earlier task is a separate diagnostic. It cannot be used to change the release counts. Des2Gen row 86 is identifiable but its original custom generation code and prompts are absent. Two other Des2Gen inputs cannot be uniquely bound.
- `python -B letters.py` and `python -B paper_letters.py` check both batches. The three-way matching omits 64 of 1,170 draws. Neither of the two anonymous score exports retains the keys to the private submissions. Keep 65 missing method scores unknown and use all observed per-method Joint passes to bound the full-allocation comparison.
- `python -B gate.py ROOT/persist.jsonl --output ROOT/gate_keep.json` restores MemGate source indices. Use its recompute option to verify them with the pinned weights. `python -B fill.py ROOT check` reconstructs inputs without live requests. The environment includes the dependencies of the original generator.
- `python -B settle.py --replay persist_draws.json --out CHECK.json` reproduces persist_outcome.json. With the private follow-up cache the equivalent source command is `python -B settle.py ROOT --export persist_draws.json --out persist_outcome.json`. Sampling units are the 130 components of tasks linked by identical source text. The percentile intervals resample these groups jointly across comparison arms and tracks.

## Live follow-up

Use the three configured USTC slots, one process at a time. Every call sends only one task and the inputs for its own stage. Qwen3.8-Flash uses the configured qwen3.8-flash-next endpoint. The non-streaming connection changes transport. Keep the original prompts and sampling parameters. The initial budgets match the original 8,192-token adaptation. The MemAdapter pilot exhausted all 36 attempts on 12 first stages at that limit. Long runs raise the intermediate limits to 24,576 and 16,384. Subsequent long final answers can use up to 24,576 tokens. A MemGate terminal reply that still reaches 24,576 tokens may receive one final 32,768-token attempt using last_gate. No changes to the QAMC policy. The RPEval retry at row 149 uses the intermediate extension only.

The phases of `fill.py ROOT` are pilot, extend and remaining. The original long-output pilot requires at least six of nine ratings before expansion. After a service outage, run test for a single missing MemGate job and resume for unscored transport gaps. The cache binds generation by request and draw, grading by request. Receipts retain provider errors, answer hashes and reported usage. A timeout does not establish whether the remote call incurred a charge. Completed calls are never intentionally repeated. Do not publish the calls directory.

The service did not advertise RPM or concurrency limits in the response headers. The account holder subsequently confirmed independent quotas of 20 starts per minute and 15 concurrent requests per slot. Each slot now spaces starts by at least 3.05 seconds and the pooled scheduler also spaces attempts across slots. See the timing summary for dispatch and delivery counts. A window with multiple 429s triggers one reduction and respects all reported deadlines. Stop new work on a missing route or sustained service failure.


### Final completion rule

After resolving the transport failures, use shared_run.py for the remaining truncated MemGate terminal reply and all MemAdapter slots that exhausted their three JSON attempts without a valid first stage. For the latter, allow one fresh deployment with the same prompts, sampling settings, author parser and three-attempt policy. The previous three invalid JSON outputs remain in the journal. Only the first valid result in a slot contributes, and the unresolved state before this additional deployment is available separately. Never regenerate on a valid grade. These follow-ups and the supplementary crossed study use one dispatch clock.
