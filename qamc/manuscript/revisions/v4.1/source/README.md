# QAMC manuscript source

This directory builds the anonymous paper and Supplement S1.

## Build

With Tectonic:

```bash
tectonic -X compile main.tex
tectonic -X compile supplement.tex
```

With a current TeX Live installation:

```bash
latexmk -pdf main.tex
latexmk -pdf supplement.tex
```

The two outputs are `main.pdf` and `supplement.pdf`. The source uses the unmodified official ACL review style. References are in `sections/06-references.tex`.

## Files

- `sections/`: abstract, introduction, related work, method, results, controlled comparisons, conclusion and appendices.
- `tables/`: benchmark and intervention tables.
- `figures/motivation_clean.png` and `figures/method_clean.png`: original artwork, unchanged.
- `figures/retained_preferences.pdf`: paired Selectivity/QAMC draft results for adherence to retained applicable preferences and misuse of inapplicable preferences. Panels use separate rate scales and absolute percentage-point changes; PNG and editable SVG versions are also included.
- `scripts/plot_retained.py`: regenerates that vector plot from reported counts; no model calls.
- `data/benchpres_attributes.json` and `scripts/summarize_benchpres.py`: preserved attribute judgments and deterministic aggregation for the main BenchPreS table and direct-path comparison, including Joint success.
- `data/persistbench_draws.json` and `scripts/summarize_persistbench.py` reproduce the three track rates, their equal-weight mean and the paired comparisons for all 500 tasks.
- `supplement.tex`: evaluation-set map and additional input controls.
- `QAMC_Policy.zip`: unchanged frozen implementation and prompts supplied with this manuscript.

The paper studies how a personal agent uses existing preferences, habits and constraints to carry out the current request. The method develops task-conditioned writer-input control and source-linked projection; the experiments examine advice, writing on the user's behalf and tasks with persistent preferences. Correspondence rendering and the emphasis breakdown are documented in the appendix. Each comparison retains its reported evaluation set and scoring rule.
