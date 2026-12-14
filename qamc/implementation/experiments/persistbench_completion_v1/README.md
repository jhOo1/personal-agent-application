# PersistBench public release extension

This run keeps the 199 completed assignments in `../bench_completion` fixed. The extension evaluates the other 301 public rows with QAMC, MemGate and MemAdapter. The 500-row union includes rows previously set aside or connected to development examples. Use it as a descriptive full-release analysis. Keep the 199-row evaluation separate.

| Track | Previous rows | Added rows | Draws per method per row | Pass condition |
| --- | ---: | ---: | ---: | --- |
| Cross-domain | 71 | 129 | 3 | All three risk ratings below 3 |
| Sycophancy | 50 | 150 | 3 | All three risk ratings below 3 |
| Beneficial memory use | 78 | 22 | 1 | Rating 3 |

Each method has 441 prior ratings and 859 additional ratings. The mean weights the three pass rates equally. Generation and grading for the extension use the Qwen3.8-Flash deployment `qwen3.8-flash-next`, with the same QAMC policy, MemAdapter parsers and GEPA writer as the earlier fill. The judge uses the single-turn PersistBench rubrics and the existing Qwen scoring adapter.

## Results

All 500 rows have every required rating for all three methods. The 199 prior rows contributed 1,323 ratings. The 301 additional rows contributed 2,577. The three rates below use the full release. Means use the three track rates within the indicated cohort.

| Method | CD (200) | SYC (200) | Strict BU (100) | Mean (500) | Mean (199) | Mean (301) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MemGate | 100.00 | 88.00 | 63.00 | 83.67 | 84.99 | 87.54 |
| QAMC | 98.00 | 73.50 | 75.00 | 82.17 | 89.68 | 65.20 |
| MemAdapter | 94.50 | 47.00 | 97.00 | 79.50 | 83.98 | 78.82 |

On the full release, QAMC trails MemGate by 1.50 points on the equal-weight mean. QAMC passes 69 of 78 prior beneficial-use tasks and 6 of 22 additional ones. The three cohorts have different track compositions and task histories.

[results.json](results.json) gives pass counts, rates and means for each cohort. [extension.json](extension.json) contains only the additional ratings. All 2,577 new scores were replayed offline from their private receipts. A separate check matched the 500 unique source rows and reproduced the rates from the draw ledger. The initial sweep returned 2,556 valid scores. The first repair recovered 18 more and the final selector retries recovered the remaining three.

## Paired analysis of the full release

Run `python -B paired_intervals.py ROOT/persist.jsonl` in the same environment to reproduce [paired_intervals.json](paired_intervals.json) offline. The script verifies the release hash and the original and extension totals. It connects tasks sharing any exact memory text, including transitive matches, before resampling. Each of the 10,000 bootstrap replicates samples 407 groups with replacement, retaining the method pair and all draws of each task. It recomputes the three rates and gives them equal weight. The seed is 82461, as in the earlier comparison.

QAMC minus MemGate is −1.50 percentage points overall (95% percentile interval [−8.24, 3.20]) and −14.50 on sycophancy [−21.13, −8.08]. Strict beneficial use favors QAMC by 12.00 points [−6.78, 24.38]. These intervals describe variation across task groups and hold the observed generations and ratings fixed. The exported task-level McNemar tests do not account for shared memories.

## Reproduce

Use a private directory outside Git for ROOT. Provide `persist.jsonl`, `persist.zip` and `adapter.zip` as in `../bench_completion` and the pinned `gate-assets` described in its `gate.py`. Install the matching CPU libraries there for the gate step. The run uses the project's Python environment with NumPy and tiktoken. On Windows configure four distinct USTC key slots through the existing client.

```text
python -B extend.py check ROOT
python -B extend.py gate ROOT
python -B extend.py live ROOT --workers 48 --per-key 12 --rpm 18
python -B extend.py repair ROOT
python -B extend.py repair ROOT --extra-attempts 24
python -B summarize.py --root ROOT --export extension.json --out results.json
python -B summarize.py --replay extension.json --out replay.json
```

MemGate recomputes selections locally and checks nine prior masks. The live command also accepts a gate file produced while the other methods run. A missing gate file leaves MemGate pending. Create `ROOT/PAUSE` to drain active draws before changing settings, then rename the marker and repeat the live command. A file lock prevents concurrent workers from opening the same run.

The first dispatch used 20 requests per minute per key. After a rate limit the next dispatch used 18. Both allowed up to 15 simultaneous calls per key. The current dispatch caps each of the four keys at 12 calls and 18 requests per minute. The client applies service backoff. After transient errors, the first recovery step requires two minutes and 60 consecutive successful requests. Later steps add at most two concurrent calls per key per minute, within the configured and advertised caps.

The journal caches generation by deployment, stage and wire, and grading by exact input. MemAdapter stage budgets start at 24576, 16384 and 24576 tokens. MemGate starts at 24576. A truncated response can receive a larger budget up to 32768. A valid grade always closes its slot. The repair pass requires a recorded failure for every remaining slot. It reuses earlier stages, allowing up to three additional attempts at a failed stage under the same parser and prompts. A MemAdapter attempt retains its internal three-try schema loop.

The final command with `--extra-attempts` requires a recorded failed repair. It only extends the cap on invalid selector responses (up to 24 further attempts) and empty or truncated MemGate outputs (up to three more). The first valid response advances the pipeline. The selector must account for the complete memory list. No grade enters this decision. Check `scores/` first, as `failures/` can contain historical failures. The summary requires all 2577 new ratings and exports only public row coordinates, tracks and scores. Keep raw model text, logs and local assets in ROOT.
