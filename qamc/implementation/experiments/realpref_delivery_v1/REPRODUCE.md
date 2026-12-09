# Reproduce the RealPref delivery assessment

The [protocol](PROTOCOL.md) was frozen at `62687f09`. The [quality sensitivity analysis](QUALITY_PROBE.md) was registered separately at `8b6ce959` before any benchmark grades were inspected. The runtime uses the integrated entry at `893eb153`. The author's open-response generator and scoring helper are loaded from a pinned Git release. This directory does not bundle any of the author's dataset or scoring templates. Download them from the [pinned upstream repository](https://github.com/GG14127/RealPref/tree/3493fe23c1a5cabee699bfb071c5d6b789e00dce).

## Frozen enrollment and private execution

Use the existing Python 3.12 research runtime with tokenization and the CUPID transport dependencies available. Configure the established research gateway and set `PYTHONPATH` to the full research checkout's `src` and root. Clone the upstream RealPref repository and select its pinned commit, then run this from the experiment folder:

```sh
python3.12 -B trial.py prepare --author "$realpref_checkout" --root "$private_run"
```

This checks the runtime and source revision, reconstructs the author's full history independently, proves that removing the target did not change the event history, and freezes the request corpus. This step issues no model requests. The final freeze enrolled 16 identities with 18–25 source sessions apiece. The freeze digest was `96bb32b153ce7a813ccccd914a98274846599424cc77f4c216245dbcce66c917`.

Run the registered allocation by replacing `prepare` with `run`. Preserve the path and receipts when resuming. The runner checks the frozen digest before any dispatch, reuses completed or uncertain receipts and never retries a completed wire. Pending requests will stop when a `STOP` file is placed in the run folder. Preserving the run folder also preserves consent and benchmark boundaries. No original QAMC benchmark reserve participates.

After the primary comparison has settled, `quality_probe.py --author "$realpref_checkout" --root "$private_run"` reconstructs the exact already scored drafts from the archived helpfulness request. Add `--run` to send the frozen secondary scoring requests. This does not request new answers. A different model alias or different prompt belongs in a separate protocol. The primary grader uses the alias named in the release CLI. The published [paper's §5.1](https://arxiv.org/html/2603.04191#S5.SS1) names Claude Sonnet 4 for open-ended generation, while this comparison uses GPT-4.1 through the project gateway. Its results must be labeled as a project comparison.

## Offline verification

`archive.py "$private_run" .` reconciles transport counts, removes source order and publishes only scores, status counts and usage aggregates. The original, private `SETTLED.json` is enough for `settle.py "$private_run"` to recompute the paired means, missingness intervals, and frozen outcome. After publication, `settle(ANONYMOUS.json contents)` recomputes the same primary result without model requests, credentials, case identifiers or benchmark files.
