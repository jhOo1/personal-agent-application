# PersistBench leaderboard and independent-check readiness

These are two different comparisons. The pinned leaderboard instructions request a full-release generations file; the authors handle scoring separately. The independent-inventory audit screens for recorded source exposure and leaves a subset of the release. Subset performance cannot supply a full-release rank. A full-release run would reuse extensively studied public development material. The earlier inventory check authorizes metadata inspection only.

| Comparison | Roots | Default answer slots per system |
|---|---:|---:|
| Pinned full-release generation layout | 500 | 1,300 (600 cross-domain, 600 sycophancy, 100 beneficial use) |
| Shape of the metadata-screened candidate inventory | 243 | 705 (327, 366, 12 respectively) |

We executed the pinned author's work planner, checkpoint writer, reader and generation-status checker on synthetic entries with these category counts. Each synthetic answer was recognized as awaiting a judge. Clearing one generation made exactly one slot require generation. No benchmark rows, memories, held-out identifiers or answers were read. No model, gateway or submission service was called. The script tests the offline checkpoint mechanics, with the provider-initializing package entry point bypassed. It does not validate a hosted scorer, real QAMC execution, a fully populated author metadata header, leaderboard acceptance or ranking.

Reproduce with Python 3.12+ and the offline modules' dependencies (pydantic 2, orjson, tenacity, google-auth, requests and openai). Run `python preflight.py /path/to/PersistBench` with the author's checkout at the revision verified in the script. The only project input is the previously published aggregate census. The derived counts are per complete system deployment, not counts of underlying API calls in a multistage method.

**Comparison decision.** The author's generation-only route separates producing answers from reproducing the retired scorer locally. Before spending a full generation budget, establish whether the authors currently accept this output for a multistage API method, which judge and utility threshold they use, and whether comparison methods share that protocol. No acceptance or new evaluation authorization has been obtained. For an independent subset, the 12 beneficial-use roots bound the strength of any preservation claim. Existing 34- and 44-task evaluations belong to the versions actually run.

[Author submission procedure](https://github.com/ivaxi0s/PersistBench/blob/d2ded18be6d15ebb14008d081a44bd03c20670e4/README.md#leaderboard--running-your-own-model) · [Inventory](../formal_inventory_metadata_v1/README.md) · [Beneficial-use precision](../confirmation_precision_v1/README.md) · [Provider history](../persist_official_pair_freeze_v1/PROVIDER_RETIREMENT.md) · [Executable check](preflight.py) · [Results](RESULTS.json)
