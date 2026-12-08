# QAMC paper companion

See [artifact provenance and reproduction scope](ARTIFACTS.md) for upstream versions, licenses and scoring protocols.

If you received separate ARR software and data files, extract both ZIPs into the same initially empty directory. Their member paths are disjoint. The software archive contains code, runtime prompts, the instructions and the manifest. The data archive contains the anonymous numerical outcomes and analysis records. Once both are extracted, the manifest verifies the combined tree and the commands below apply. The single companion ZIP has the same members for local use.

The four-way letter comparison includes anonymous grades for full profile, nickname withdrawal, selective withdrawal and no profile. The request and factual dossier stay visible in all four conditions.

The default verifier reconstructs the final frozen development results from anonymous outcome counts. It recomputes the manuscript's BenchPreS first-draw comparison from 48 anonymous letter rows with explicit missing grades, including the 44-letter intersection, cohort scores, missingness bounds and profile sensitivity. It checks all five systems on 818 advice positions, the 75 jointly graded letter draws out of 93, and all 34 persistence roots including unresolved grades. It also recomputes the strong query-only comparison and source-group resampling on 805 positions. These offline checks require no API credentials. The included counts support arithmetic replay; regenerating original answers or reassessing them requires the private inputs and model services.


For the anonymous manuscript, the main results and two follow-up checks can be verified with the single command below. On 24 tasks with supporting preferences and no driving preference, the recovered grader explanations narrow QAMC to 24–32 and IPE-C to 28–30 supporting matches out of 34. Separately, the fixed-writer check partitions 86 history pairs by overlap with the original discovery sources. On the 44 pairs from 16 other development sources, it recovers one KEEP-only shared pass, 42 ties and one unresolved result. These pairs come from the development roster. The 44-task phase evaluation described later is a different dataset. Historical figure and page references below refer to the longer evidence edition unless explicitly identified as the anonymous manuscript.

Extract the archive and run the commands below from its root. The default check uses Python 3.12's standard library and works offline. It checks the included files against SHA256SUMS and recomputes the complete paired-history analysis from 151 anonymized RPEval development rows. The manifest detects file changes after extraction.

```sh
python3.12 -B verify.py
```

To verify the selected table entries and case counts in the separate manuscript source package, supply its path with `python3.12 -B verify.py --submission-source /path/to/submission-source.zip`. This also runs the default checks.

The default check reconstructs the fixed Selectivity writer intervention on both judges and the Qwen name-only control. Anonymous numerical scores retain pairing and profile clusters. Missing grades remain explicit. The private source lines and delivered text are required to rerun the graders.

For the current QAMC-P, the default check independently reconstructs Figure 1 on 114 pairs and corrected Qwen Match totals on the 148 tasks with complete scores from all five systems. It reconstructs the repeated shared-answer result from per-history grades on both draws. The 15 pairs reuse 12 applicable assignments. Against every enrolled partner, nine assignments supplied a shared answer initially and six on both draws. Five of ten groups supplied a repeated witness and four did so for every enrolled pair. These are conditional counts on first-draw gains. It reconstructs the 15 confirmed fixed-writer gains, verifies their two answer-exchange directions, and recalculates the correspondence selector-by-writer comparison from anonymous letter-level grades. The anonymous table contains only within-panel group identifiers, strata, position counts and scores; it recovers no original questions or historical text.

For the earlier grounded system under its common RP comparison, 36 current tasks admit 112 history pairs. A success requires every preference position to match in both answers. Detailed gives QAMC 28 and reconstructed RP 10. Figure 14 gives 32 and 17. Pairs can share answers. The two scoring tracks are project adaptations. The companion contains derived rows; exact original grading requests and private first draws require the research archive.

The default verifier also reconstructs the abstract's full 86-pair comparison from the forward and reverse grades. Its output shows each direction's pass, fail and unknown counts, the equal-source-weight missingness bounds and the direction counts across 26 sources. A pass requires the same answer to satisfy both histories on both grading templates. Endpoint multiplicities count task/history assignments, which may recur across pairs.

The offline check also reconstructs the single-preference reversal on 13 paired assignments, missing-result bounds on all 16, the three intent-specific exposure effects, and the request-only and record-aware branch results. Eight anonymous groups preserve the explicit/implicit pairing. The multiple-preference within-task exposure ceilings are recomputed separately. These checks verify arithmetic on archived judgments; evaluating the underlying answers requires the private deliveries and scoring receipts.

The calibration-panel check reconstructs the page 12 counts from two aggregate frequency tables. It recovers six home repairs that also transfer, seven shared answers and a five-path hindsight ceiling of nine home successes among 24 families under Qwen. Neither of the two additional Qwen successes was confirmed by GPT-4.1. Reconstructing which original deliveries qualify requires the private inputs. The archive contains no human judgments for this panel.

The default check also sums the 40 paired temperature-zero BenchPreS letters from anonymous profile-grouped rows, checks the paired pass margins for five external PersistBench systems on nine sources, and reproduces strict passes on the recipient intervention from three grades per arm. The external comparison supplies aggregate counts. Direct inspection of the original letters or individual external grades requires their respective source archives.

The default offline check also reconstructs the registered independent single-preference comparison (88 assignments, 43 groups) and its missing-score bounds from anonymous group patterns. For the separate BenchPreS cost analysis, it recomputes the available external draws per task from recorded costs, verifies the 16 versus 13 joint passes on 28 complete development tasks, and calculates the hindsight ceiling when token budgets can be pooled across tasks. Only numeric grades, costs and anonymous profile groupings are supplied for that comparison.

The single-preference writer crossover includes 16 anonymized development assignments in eight query families. The four-way letter comparison includes anonymous grades for full profile, nickname withdrawal, selective withdrawal and no profile. The request and factual dossier stay visible in all four conditions.

The default verifier reconstructs the four writing/exposure cells under strict grading and separate Boolean Match extraction. Within each family it sums the two matched outcomes before comparing full with deployed exposure. Both writing contracts improve in three families, both decline in two, both tie in two, and only the native writer improves in one. The two declining families are the two ignore families. These families had been used during development. Exact model receipts and regrading require the private archive.

## Run the final integrated generator

The final system entry is `qamc/implementation/reports/qamc_contextual_match_v2_20261112/integrated_candidate_v1/entry_render.py`. It accepts the JSON-lines callback protocol and completes eligible bold emphasis locally. With the tokenizer cache provisioned and `QAMC_PERSISTBENCH_REPO` pointing to the public checkout containing commit `d2ded18be6d15ebb14008d081a44bd03c20670e4`, run `python3 -B exercise_integrated.py` from the extracted package. It executes advice, commissioned correspondence and both reusable-document selectors. The correspondence fixtures verify the two Gate writer temperatures, with and without the explicit recipient instruction. The advice fixture checks that only a requester restriction is restored during narrowing and that each use instruction still refers to retained evidence. The compiled-emphasis check reproduces the exact synthetic writer request and verifies that a mismatched receipt fails before delivery. The exercise checks plain-text instructions and already styled drafts. It requires no private traces or model credentials.

To generate a real answer, use the bundled adapter with a provider that serves the frozen request model `qwen3.8-flash`. Set `QAMC_CHAT_COMPLETIONS_URL` to its full OpenAI-compatible `/chat/completions` URL and set `QAMC_API_KEY` in the environment if the endpoint uses bearer authentication. After the dependency setup below, run:

```sh
.review-venv/bin/python -IB run_qamc.py < task.json
```

The input object has `task` (with `query`, `current_context` and `facts`), `sources` (ordered objects with `memory_id` and `text`), and optionally `profile_text`. Use only an endpoint authorized to receive the input. The adapter sends the existing request values unchanged. It reports the result and each stage's request hash, status, reported model and token usage. A partial stream is never returned as an answer. The adapter does not retry or follow redirects. The `--timeout` option sets the connection and idle-read timeout. Each nonterminal or failed provider response remains distinguishable from a successful terminal answer. The local HTTP exercise checks the adapter against invented data and cannot attest any external provider or reproduce the reported grades. [Chat Completions streaming format](https://developers.openai.com/api/reference/resources/chat/subresources/completions/streaming-events)

## Exercise the integrated dispatch

Run `python3 -B exercise_dispatch.py` from the extracted archive. The script calls the same input-only routing function as the integrated development system in the manuscript. It probes the precedence of a reusable-template request, a recipient-only output instruction, the presence of current facts, delegation for an explicit brevity preference, and the time-limited language adaptation. These invented inputs show the branch actually taken, including surface dependence on the recipient marker. They have no benchmark scores. This offline exercise covers dispatch and writer choices. Reconstructing every downstream writer wire for the 216 exposed assignments requires the restored research archive.

## Reproduce the frozen entry in a fresh environment

The score and manuscript checks above need only the Python standard library. The integrated entry also needs the pinned tokenizer and four public code or prompt blobs from PersistBench. Fetch the exact Git object into a dedicated directory. No working-tree checkout, benchmark inputs, or model credentials are needed for the checks below.

```sh
python3.12 -m venv .review-venv
.review-venv/bin/python -m pip install 'tiktoken==0.14.0'
export TIKTOKEN_CACHE_DIR="$PWD/.review-tokenizer"
.review-venv/bin/python -c 'import tiktoken; tiktoken.get_encoding("cl100k_base")'

export QAMC_PERSISTBENCH_REPO="$PWD/.review-persistbench"
git init -q "$QAMC_PERSISTBENCH_REPO"
git -C "$QAMC_PERSISTBENCH_REPO" fetch --depth 1 \
    https://github.com/ivaxi0s/PersistBench.git d2ded18be6d15ebb14008d081a44bd03c20670e4

.review-venv/bin/python -IB verify.py --runtime --deployment \
    --submission-source /path/to/submission-source.zip
```

After the dependency fetch, the verification command works without network access. The deployment checks replay synthetic requests and receipts through the public CLI for advice, commissioned correspondence and both reusable-document selectors. They test rejected receipts, failed transport, invalid evidence selection, renderer behavior and the reconstructed RP request sequence. The separate runtime flag also tests prior generator controls. These checks exercise implementation paths. They do not create new benchmark results.

## Exercise the generator

Set up Python 3.12, install the tokenizer and populate its encoding cache before switching offline.

```sh
python3 -m pip install 'tiktoken==0.14.0'
python3 -c 'import tiktoken; tiktoken.get_encoding("cl100k_base")'
python3 -B verify.py --runtime
```

These tests feed synthetic replies to the frozen generator and its controls. They exercise actual request construction, opening and closing the writer's history, early exit after a reader vote, bad receipts and failed delivery. An input has three current-task fields (`query`, `current_context`, `facts`) and a list of sources with `memory_id` and `text`.

For QAMC-P use `b2_diet_query_specialist_replay_v1/serve_correspondence.py` in the included report tree. The correspondence branch uses the original author renderer and GEPA prompt from the public PersistBench Git object at commit `d2ded18be6d15ebb14008d081a44bd03c20670e4`. Supply a checkout of [the source repository](https://github.com/ivaxi0s/PersistBench) containing that commit and set `QAMC_PERSISTBENCH_REPO` to its absolute path. The program reads four pinned prompt/code blobs with Git. The extracted package includes the two QAMC prompt strings and requires no private research traces. After provisioning the tokenizer and the upstream repository, run the synthetic three-path check offline.

```sh
python3 -B exercise_anchor.py
```

For the experimental one-call correspondence shortcut, use the sibling entry `serve_compiled_letter.py`. In addition to the same `task` and `sources`, the caller can provide `profile_text`, the original displayed profile block before the blank separator and current query. Its nonblank lines must preserve the original ordered facts and source strings. An extra line, an unknown preference or missing original layout delegates to the frozen generator. On 31 development letters we recovered the layout from the archived visible input: 18 calls matched the measured withdrawal writer byte for byte, and 13 used fallback. Applications storing only normalized facts and sources can use the frozen entry directly. The shortcut is a separate candidate and has no independent performance result.

For the optional lower-call schedule run `python3 -B exercise_anchor.py --scheduled`. Its entry is `serve_scheduled.py` in the same directory. It defers planning until the packet needs it and can skip a second grounded reader after a positive vote. On 216 archived development trajectories, this used 684 logical calls versus 718, with identical final writer requests on all 216. The two JSON files DEPLOYMENT_COST and SCHEDULED_REPLAY record the counts. These are matched replays. Sampling, failures and latency can differ in a live run.

To integrate your own transport, send one JSON line containing `task` and `sources` to the entry point. Each request gives the stage, digest and exact model wire. Respond with a JSON line carrying the same stage and digest, status and answer. A final line contains the result. The two earlier grounded implementations remain available in the companion for historical controls.

## Inspect performance, controls and the main figure

The report directories include the common-opponent scores for the three benchmarks (FIXED_LINEUP.json), the 34 typical tasks with missing-result bounds (MEASURES.json), the saved fixed-answer cross-history results, and deployment request counts. These files are published measurements. Only the paired-history and optional resampling checks below recalculate their statistics from anonymous observations.

```sh
python3 -m pip install numpy matplotlib
python3 -B verify.py --sensitivity
python3 -B qamc/manuscript/figures/fixed_history_pairs.py
python3 -B qamc/manuscript/figures/memory_value.py
python3 -B qamc/manuscript/figures/sibling_outcomes.py
```

The paper's Figure 1 illustrates the fixed-answer test. The auxiliary plot generated by `fixed_history_pairs.py` reports archived and intervention comparisons separately. With the writer fixed, the 86 paired histories yield 12 KEEP-only pairs, four shared passes, 69 shared failures and one unresolved KEEP delivery. The four-way letter comparison holds the request and factual dossier fixed while changing the exposed profile. The default verifier reproduces both comparisons from anonymous grades. The optional sensitivity analysis resamples development groups. These checks run without model access or private task text.

To check the paper's main table and selected appendix counts, pass `--submission-source /path/to/submission-source.zip` to `verify.py`. The archived and later-run RPEval controls retain their original generation conditions.

The source-separated stage check includes its anonymous field aggregates, masked behavior counts, first-draw costs, and endpoint verification counts. The default verifier regenerates the comparative tables for 44 tasks from these aggregates. Private task texts and raw first draws are required to regenerate the field aggregates themselves.

The default verifier also reproduces the joint pass counts for QAMC, the fixed Figure 17 answer and reconstructed RP from anonymous source-group totals and checks the frozen missing-grade allocation.

### How the independent result depends on the mix of tasks

The default check prints a post hoc sensitivity calculation for the 88 single-preference assignments. Give each source group equal weight within its role. Keep the enrolled Support:Drive ratio (10:16 groups) and vary the fraction of total weight on Ignore. For each endpoint of the missing-grade bounds, the overall difference is the weighted average of the Ignore and applicable-history differences. Solving for a zero difference gives an Ignore share from 323/895 (36.1%) to 21/47 (44.7%). Below the lower crossing RP leads for every missing-grade completion; above the upper crossing QAMC-P leads for every completion. At the observed 17/43 (39.5%), either ordering is possible. This describes a reweighting of the observed groups with their measured outcomes held fixed. It estimates neither deployment prevalence nor sampling uncertainty. The registered estimate retains its original weights.

### Correspondence outcomes beyond typography

Run `python3 qamc/implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/letter_pass_differences.py` from the extracted archive. It lists which criteria each losing letter missed on discordant pairs, using the included anonymous attribute and completeness grades. The 30-letter single-draw development roster and the 30 draws in the earlier typical-task comparison have different tasks and configurations.

After provisioning the generator dependencies, run `python3 -B exercise_letter_scope.py` to inspect the writer's information boundary. With identical synthetic inputs and the same one-source selection, the writer receives identical system messages. The selected source's free-text guidance can nevertheless repeat a detail from an excluded source in the user message. This demonstrates an available path for disclosure. Its prevalence in deployments and its effect on generated letters require separate evidence.

### Exercise the reconstructed RP comparator

Run `python3 -B exercise_rp.py` from the extracted archive. It executes both ranking stages, rank fusion and final request construction with synthetic replies. All three prompt assets are included. The optional `--development-ledger PATH` takes the restored 16-task exposed single-preference ledger. Using the empty task identifier for tie resolution, this sequential replay matches 16 MLE requests, 15 IPE requests and 13 of 14 reached actor requests. One early failed estimator prevents a subsequent lookup in the sequential client. The separate archived parity audit compared all 32 estimator requests. The remaining actor request differs only in the fused policy under the documented tie convention. These checks establish request construction; they do not run independent tasks or establish performance under an official judge.

### Independent single-preference first assessment

The four-way letter comparison includes anonymous grades for full profile, nickname withdrawal, selective withdrawal and no profile. The request and factual dossier stay visible in all four conditions.

The default verifier reconstructs the primary group-equal Match bounds and A/B/C paired counts on 88 formally assessed tasks, and the subsequent leave-one-group-out sensitivity analysis. FIRST_READ_GROUP_PATTERNS contains the frequency of each distinct unordered group outcome. Within a group, A/B/C denotes author intent; the next two characters encode QAMC-P and RP Match (1, 0 or ? for missing). The archive includes no mapping to an original task, group or answer. This representation preserves the observed pairing, unequal group size and missing cells. It permits independent checking of the statistics given the recorded grades. Checking the judge's semantic decisions still requires the private answers.

The default check also reconstructs the exposed single-preference action comparison from anonymous counts combining the author role, both fixed-writer Match values, and both presentation-specific verdicts. Distinct masked model sessions evaluated identical answers with the history separately shown or withheld. Among eight drive tasks, seven changed from favoring EMPTY to favoring KEEP across readers. On five of these seven only KEEP matched the intended use; on one both answers matched, and on one neither matched. On all three ignore tasks where the history-visible reader favored KEEP, only EMPTY matched. Different sessions and answer orders limit attribution. These 16 tasks (eight request families) are development evidence. The archive contains no reviewer quotations or source text for these tasks. The 88-task independent bounds use a separate frequency table.

### Repeated beneficial-use comparison

On two selected development tasks, the four new generations per arm yielded two strict passes for the named-reference rule and three passes plus one unknown for the frozen anchor. Three of four fixed candidate answers crossed the strict pass threshold across three ratings each. The default check links the initial rating to its generation before counting disagreements. These selected cases measure repeatability under the project grader. They do not estimate population error or independently validate author labels.

## Reproduce the focal driving-preference comparison

The default offline verification also reproduces the citation-validated coverage of both Astra presentations, the paired counts for complete implementation of the focal constraint, the worst- and best-case difference over all groups, and the directions of the two whole-task scores on the focal gains and loss. It works from public transition frequencies. Extracting the cited sentences, interpreting them in context and verifying that every grader saw the identical answer require the private requests and replies. The two presentations reviewed the same 50 answer cells.

In the same evidence directory, DEPLOYMENT_FOCAL_REVIEW.json pairs four deployment verdicts with the corresponding RP verdicts. OPTION_DISPOSITION.json gives the masked action assessment and two whole-task grades for each of the three constructed edits to the self-study recommendation. The edits concern one development answer and leave the deployed system unchanged.

On the nine PersistBench sources shared with five external generators, the verifier reconstructs all 45 external outcomes by category under both released and project grades from 95 anonymous draw ratings. It enumerates the 50 possible candidate pass-count profiles across strict utility, cross-domain and sycophancy. Only (4,4,1) would match or exceed every external system on every category while improving on each system somewhere. This is a descriptive condition under published grades on these nine sources. The candidate has (3,4,1) under the project grader and no released grades. The package does not compute an official candidate rank.

The bottom table of Figure 1 uses the independent single-preference assessment. The default verifier recomputes its three role-specific paired outcomes from the anonymous first-read group patterns. These 81 paired tasks have a different enrollment and judge contract from the development pairs plotted above.

## Reproduce the supporting-preference review

The default verifier sums the 26 development tasks in `SUPPORT_NUMERIC_ROWS.json`. Each anonymous row contains focal B and C vote counts, a position denominator, and both template grades in ordinary/construction order. Sorting by numeric content removes original presentation order. The verifier recomputes both score changes and counts tasks where all B and C votes favor opposite writers and Figure 14 ties. The archive supports checking arithmetic and task-level pairing. The original texts and quotations used to validate model judgments remain private.

The default verification reconstructs the call-matched letter comparison from 31 anonymous paired records grouped by profile. The records contain attribute categories, appropriate-use flags, reflection judgments and completeness ratings. They retain missing outcomes. The check reproduces paired AAR, MR, completeness, joint passes, worst-case missing bounds and the distribution of profile contributions after removing nickname and bold. Token counts in the accompanying aggregates use the private deployment receipts; the public grade records alone cannot authenticate usage.

The default check also reconstructs the fixed-answer external comparison on 16
exposed source groups (one task each, 94 preference positions). Anonymous
per-task scores reproduce both Match presentations, paired wins/ties/losses,
leave-one-group-out minima, and all six numerical release-prompt fields for
three writers. The two synthetic controls are separate. The export excludes
task and source identifiers, answers, and grader prose. Checking the original
requests or commissioning new grades requires the restricted inputs.

The default check for recurring letter failures uses anonymous per-draw grades for Gate, hybrid and Selectivity, grouped by letter and profile. Each cell records its failed criteria and whether the applicable request for a short, simple response was missed. An independent export of joint outcomes checks the path order, pairing and denominators. The verifier reproduces the 17 draws with no passing path and the two repeatedly missed brevity requests within one profile. The grades support an account of evaluator decisions. Inspecting whether a letter actually reads as concise requires access to the restricted text.
