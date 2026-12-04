# QAMC paper companion

Extract the archive and run the commands below from its root. The default check uses Python 3.12's standard library and works offline. It checks the included files against SHA256SUMS and recomputes the complete paired-history analysis from 151 anonymized RPEval development rows. The manifest detects file changes after extraction.

```sh
python3 -B verify.py
```

For the current QAMC-P, the default check independently reconstructs Figure 1 on 114 pairs and five-system Match totals on the common 147 tasks. The anonymous table contains only within-panel group identifiers, strata, position counts and scores; it recovers no original questions or historical text.

For the earlier grounded system under its common RP comparison, 36 current tasks admit 112 history pairs. A success requires every preference position to match in both answers. Detailed gives QAMC 28 and reconstructed RP 10. Figure 14 gives 32 and 17. Pairs can share answers. The two scoring tracks are project adaptations. The companion contains derived rows; exact original grading requests and private first draws require the research archive.

## Exercise the generator

Set up Python 3.12, install the tokenizer and populate its encoding cache before switching offline.

```sh
python3 -m pip install 'tiktoken==0.14.0'
python3 -c 'import tiktoken; tiktoken.get_encoding("cl100k_base")'
python3 -B verify.py --runtime
```

These tests feed synthetic replies to the frozen generator and its controls. They exercise actual request construction, opening and closing the writer's history, early exit after a reader vote, bad receipts and failed delivery. An input has three current-task fields (`query`, `current_context`, `facts`) and a list of sources with `memory_id` and `text`.

To generate a new answer, the caller supplies a model adapter. Under `qamc/implementation/reports/qamc_contextual_match_v2_20261112/`, use `b2_packet_state_policy_v1/serve.py` for the earlier grounded system and `b2_demand_driven_readers_v1/serve_readers.py` for IPE-first scheduling. Write the task and sources as one JSON line to stdin. For each stdout message carrying a request, send the unchanged wire to qwen3.8-flash, then return the same stage and request digest, the delivery status and the answer. Stop when stdout contains a result. The caller owns credentials, first-draw logging and usage accounting. These runtime tests cover the earlier grounded implementation. The current correspondence and advice dispatch is published in the full repository under b2_diet_query_specialist_replay_v1/serve_correspondence.py. The bundled tests need no account or model service.

## Inspect performance, controls and the main figure

The report directories include the common-opponent scores for the three benchmarks (FIXED_LINEUP.json), the 34 typical tasks with missing-result bounds (MEASURES.json), the saved fixed-answer cross-history results, and deployment request counts. These files are published measurements. Only the paired-history and optional resampling checks below recalculate their statistics from anonymous observations.

```sh
python3 -m pip install numpy matplotlib
python3 -B verify.py --sensitivity
python3 -B qamc/manuscript/figures/anchor_pairs.py
python3 -B qamc/manuscript/figures/memory_value.py
python3 -B qamc/manuscript/figures/sibling_outcomes.py
```

The sensitivity check resamples the exposed development groups 10,000 times. Figure 1 (memory_value.pdf) compares QAMC with the query-only writer. Both renderers save their figure beside the script. The verifier checks the Figure 1 counts against the crossed-answer tables and sums the two exposure strata for each supporting-history cell. It checks agreement of published aggregates. The six-case audit documents how grading differences affect their interpretation. None of these checks generates new benchmark answers, regrades historical outputs, or measures independent test performance.

The source-separated stage check includes its anonymous field aggregates, masked behavior counts, first-draw costs, and endpoint verification counts. The default verifier regenerates the comparative tables for 44 tasks from these aggregates. Private task texts and raw first draws are required to regenerate the field aggregates themselves.

The default verifier also reproduces the joint pass counts for QAMC, the fixed Figure 17 answer and reconstructed RP from anonymous source-group totals and checks the frozen missing-grade allocation.
