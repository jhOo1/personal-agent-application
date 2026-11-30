# Figure 17 coverage run and recovery

This scope is separate from the settled 96-task crossover and the simultaneous PersistBench comparison. The final pre-dispatch plan hash is `45ab17ee2979971eb439e0bba52546f8bf2429bd5f53e95dbc8dc5709a7ffb37`. Use the original research checkout, private exposed data and the exact Figure 14 appendix TeX identified in the frozen plan. A public checkout can recompute summary tables when the deidentified wave results have been published.

| Wave | Assigned | All A / B without C / contains C | History open |
| --- | ---: | ---: | ---: |
| 1 | 61 | 25 / 10 / 26 | 29 |
| 2 | 59 | 24 / 10 / 25 | 29 |
| 3 | 58 | 24 / 9 / 25 | 27 |

The preflight generated 356 logical Actor slots and 264 unique wires. Three had prior journal entries without an independently verified completed receipt. No prior usable current-service Actor receipt matched this expanded roster. The runner performs a fresh exact lookup at every stage, including caching across waves. An unverified past attempt stays in the record and is not a semantic score.

Run each wave once from this directory under the frozen environment. Reuse a live process if present. Do not start a second process after a polling timeout. The run lock serializes wave dispatches; stage journals preserve physical receipts. A missing or failed previously issued receipt stays missing. Inspect a wave's private manifest and stage terminal states before completing an interrupted dispatch. See the guarded transport for the stage stop condition.

```sh
bash run.sh run VERIFIED_FIGURE14_TEX --wave 1
bash run.sh run VERIFIED_FIGURE14_TEX --wave 2
bash run.sh run VERIFIED_FIGURE14_TEX --wave 3
python3 summarize.py
```

On a settled wave, replace `run` with `report` to verify the local settlement against the saved receipts without new calls. `summarize.py` accepts available public wave files only and reports how many are settled. Do not use a partial table to assert full-coverage superiority.

[Protocol](PROTOCOL.md) · [Exact archive inventory](INVENTORY.json) · [Runner](trial.py)
