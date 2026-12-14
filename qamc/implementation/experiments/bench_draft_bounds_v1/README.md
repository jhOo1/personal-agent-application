# Auditing draft Joint before local rendering

This directory has no online mode. [The analysis rules](PROTOCOL.md) record
which results were already known and define the population and sensitivity
checks. The [full results](RESULTS.md) use `all_rounds.json` and `settlement.json` from the fresh Qwen collection. `interim.json` contains its first round only. The earlier half-release and complement do not enter the calculation.

## Recompute with the public files

Use Python 3.11 with the standard library in this directory.

```sh
python -B -m unittest -v test_drafts
python -B analyze.py all_rounds.json
python -B analyze.py all_rounds.json --json
```

The ledger stores one row per request in each round. Request order and profile
order are consistent across draws. A profile tag gives the compiled (C) or
delegated gate (G) route and presence (+) or absence (-) of an applicable bold
preference. The ten triples in each row give QAMC, Des2Gen and Selectivity in
that order. Each code describes a delivered grade and its evidence for the raw
Actor draft.

| Code | Meaning |
| --- | --- |
| p | Both Joint definitions pass, unchanged bytes |
| w | Only the bold waiver passes, unchanged bytes |
| f | Neither passes, unchanged bytes |
| P, W, F | Same delivered grades with changed draft bytes. Draft score unknown |
| x | Replayed terminal failure without a grade |
| ? | Unverified receipt or unavailable original |

The final four characters audit the compiled QAMC and Selectivity Actor
requests in the same profile order. A verified deletion-only comparison uses
`v`, a different request uses `d`, and an unverified pair uses `?`.
The public codes reproduce the statistics. Rechecking byte equality and the
request reconstruction requires the original local receipts. No message text,
identifying hashes of messages, API configuration or local directory is in
the ledger.

## Reconstruct the ledger locally

Use the existing BenchPreS collection root and the same Python 3.11 environment
as [the offline round checker](../bench_completion/BENCH_ROUNDS.md), including
DuckDB, the frozen policy dependencies, the three pinned source assets and the
two sibling code directories `bench_completion` and `benchpres_complete`.
The extractor finds libraries in the collection's `libs` folder and the round
checker's default local dependency folder. Supply `--libs DIRECTORY` to override
the latter. Use assertions. The program never instantiates an online client.
The same audit hook as the round checker blocks writes, networking and
subprocesses during collector import and replay. The program emits only JSON
to standard output on success. It does not acquire the collection lock.

In PowerShell set `$Root` to the existing collection root, then run the following
from this directory. The first two commands verify the interim ledger without
writing anything.

```powershell
$rows = python -B extract.py $Root --interim
if ($LASTEXITCODE -ne 0 -or (($rows -join "`n") -cne ((Get-Content -Encoding utf8 interim.json) -join "`n"))) { throw "Interim replay failed" }
```

Only after all three rounds have closed, create a separate file for the full
report. Any open position stops extraction. No prefix is reported.

```powershell
$rows = python -B extract.py $Root
if ($LASTEXITCODE -ne 0) { throw "No verified three-round ledger" }
$rows | Out-File -Encoding utf8 -NoClobber -ErrorAction Stop replay.json
python -B analyze.py replay.json
```

## Internal interim check

The first round has 1,162 scored positions and eight terminal failures.
All 156 compiled pairs passed the deletion-only request audit. The Actor inputs
share the same writer, sampling parameters, generation limit, draw position,
and instruction layout. QAMC drops three or four inapplicable preference lines
from the Selectivity prompt. The drafts are sampled separately. Thirteen QAMC
drafts changed on delivery, all on the compiled path. No original was
unverifiable among scored positions.

| Round 1 endpoint and route | N per method | QAMC draft passes | Des2Gen | Selectivity | QAMC minus Des2Gen, cluster 95% pp | QAMC minus Selectivity, cluster 95% pp |
|---|---:|---:|---:|---:|---:|---:|
| Joint, compiled | 156 | 101–114 | 107–109 | 66 | −14.74 to 14.74 | 11.54 to 41.67 |
| Joint, delegated | 234 | 101–103 | 62–66 | 44 | 8.97 to 23.08 | 17.52 to 31.62 |
| Joint, all | 390 | 202–217 | 169–175 | 110 | 1.79 to 17.69 | 17.69 to 33.08 |
| Waive bold, compiled | 156 | 101–114 | 117–119 | 79 | −21.15 to 8.33 | 3.85 to 32.69 |
| Waive bold, delegated | 234 | 106–108 | 64–68 | 44 | 10.68 to 23.93 | 19.66 to 34.19 |
| Waive bold, all | 390 | 207–222 | 181–187 | 123 | 0.26 to 15.64 | 15.64 to 31.03 |

Counts bound the number of passes on fixed assignments. The separate interval
columns resample whole requests, including their profiles. The compiled path
has one profile with no applicable bold requirement. On this profile the three
systems pass 20, 28 and 16 of 39 letters, respectively. All four no-bold
profiles still contain an inapplicable emoji preference. The waiver and the
natural no-bold subset are different checks. Neither establishes a general
advantage over Des2Gen on the compiled path.

## Manuscript readout

Run `python -B -m unittest -q test_drafts test_display`. The plotting check
uses only a synthetic fixture. The real readout takes a fully verified ledger
and the independent JSON settlement from `settle_bench_rounds.py`.

```sh
python -B display.py all_rounds.json settlement.json
```

This command refuses interim grids. It checks the raw draft pass ranges
independently, confirms every matched delivered pass count and the
per-method coverage in all three rounds, then prints LaTeX rows. Comparisons
for Direct, Model and All use the same horizontal scale. Thin intervals
come from resampling requests. Thick intervals and printed endpoints use
the original fixed assignments. Joint and the separate waiver use the
same draws. The printed endpoints round to one decimal place.
