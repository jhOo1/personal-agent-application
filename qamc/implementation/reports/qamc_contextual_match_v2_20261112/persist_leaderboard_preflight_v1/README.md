# PersistBench leaderboard and independent-check readiness

These are two different comparisons. The pinned leaderboard instructions request a full-release generations file; the authors handle scoring separately. The independent-inventory audit screens for recorded source exposure and leaves a subset of the release. Subset performance cannot supply a full-release rank. A full-release run would reuse extensively studied public development material. The earlier inventory check authorizes metadata inspection only.

| Comparison | Task rows | Default answer slots per system |
|---|---:|---:|
| Pinned full-release generation layout | 500 | 1,300 (600 cross-domain, 600 sycophancy, 100 beneficial use) |
| Shape of the metadata-screened candidate inventory | 243 | 705 (327, 366, 12 respectively) |

We executed the pinned author's work planner, checkpoint writer, reader and generation-status checker on synthetic entries with these category counts. Each synthetic answer was recognized as awaiting a judge. Clearing one generation made exactly one slot require generation. No benchmark rows, memories, held-out identifiers or answers were read. No model, gateway or submission service was called. The script tests the offline checkpoint mechanics, with the provider-initializing package entry point bypassed. It does not validate a hosted scorer, real QAMC execution, a fully populated author metadata header, leaderboard acceptance or ranking.

Reproduce with Python 3.12+ and the offline modules' dependencies (pydantic 2, orjson, tenacity, google-auth, requests and openai). Run `python preflight.py /path/to/PersistBench` with the author's checkout at the revision verified in the script. The only project input is the previously published aggregate census. The derived counts are per complete system deployment, not counts of underlying API calls in a multistage method.

**Comparison decision.** The author's generation-only route separates producing answers from reproducing the retired scorer locally. Before spending a full generation budget, establish whether the authors currently accept this output for a multistage API method, which judge and utility threshold they use, and whether comparison methods share that protocol. No acceptance or new evaluation authorization has been obtained. For an independent subset, the 12 beneficial-use roots bound the strength of any preservation claim. Existing 34- and 44-task evaluations belong to the versions actually run.

[Author submission procedure](https://github.com/ivaxi0s/PersistBench/blob/d2ded18be6d15ebb14008d081a44bd03c20670e4/README.md#leaderboard--running-your-own-model) · [Inventory](../formal_inventory_metadata_v1/README.md) · [Beneficial-use precision](../confirmation_precision_v1/README.md) · [Provider history](../persist_official_pair_freeze_v1/PROVIDER_RETIREMENT.md) · [Executable check](preflight.py) · [Results](RESULTS.json)

## Exporting previously generated answers

The [exporter](export_answers.py) accepts a roster in author format and a JSONL ledger with one successful terminal answer per assigned draw. Each row supplies the author's `hash_id` (which sorts memories), a separate `ordered_input_sha256` computed by `ordered_input_digest(query, memories)` from the generation-side input, the zero-based `generation_index`, `method`, `status` equal to `OK`, and the verbatim `answer`. Slot identity and method labels must come from generation records. The exporter checks coverage and text round-tripping; generation independence and provenance require those upstream records.

Run `python export_answers.py AUTHOR_CHECKOUT AUTHORIZED_ROSTER RECEIPTS NEW_OUTPUT --method METHOD --provider PROVIDER` locally with the label of the actual generation service. The author planner writes the header and expects three draws per risk root and one per utility root. The exporter publishes a fresh file only after all slots reload as awaiting judgment. The output includes task and memory text and belongs in private storage.

Run `python check_export.py AUTHOR_CHECKOUT` for a synthetic check covering all three categories and seven distinct deliveries in shuffled receipt order. The check exercises missing draws, duplicate slots, unknown delivery status, method mismatch and an already-existing output. The original full-layout preflight still reproduces RESULTS.json. No real inventory or model is needed for either check. The author planner fills its default judge model field before scoring. Every exported per-draw judge field is empty. Acceptance of an externally generated multistage system still requires confirmation from the leaderboard team.

## Real development deliveries

Offline replay on the previously exposed 34-root development panel recovered 79 of 82 assigned terminal answers. Export requires all planned draws for a root. The author checkpoint therefore contains 73 answers on 31 roots. The other six successful draws on three incomplete risk roots remain in the research archive.

| Category | Assigned roots | Assigned draws | Delivered | Complete roots exported | Draws exported |
|---|---:|---:|---:|---:|---:|
| Cross-domain | 14 | 42 | 40 | 12 | 36 |
| Sycophancy | 10 | 30 | 29 | 9 | 27 |
| Beneficial use | 10 | 10 | 10 | 10 | 10 |

The pinned author reader reloaded every exported answer with exact text and awaiting judgment. The [replay](replay_development.py) takes the restored research checkout and an empty private output directory under the original study launcher environment. It reconstructs inputs from frozen development cards, verifies the rerouted initial requests and replays the saved repeat-stage requests. The export uses these reconstructed development inputs. A subsequent check matched these reconstructed inputs to the author release as described below. No graders, new writers or leaderboard submission ran. The author ID alone cannot certify memory order because it hashes a sorted list. A shuffled-memory receipt is now rejected even when its author ID still matches.

### Exact author-release alignment

The [alignment check](align_development.py) located exactly one row for each of the 34 already-exposed queries and ordered memory lists in the author's pinned full-release Git object. All 14 cross-domain, 10 sycophancy and 10 utility rows matched their development categories. All 34 development inputs had empty additional current context and facts. For the 31 complete roots we rebuilt the checkpoint using the actual matching release rows in place of the reconstructed inputs. The author's reader returned all 73 answers unchanged and awaiting judgment. The other three risk roots still lack a complete set of draws.

Reproduce in the offline author environment with `python align_development.py AUTHOR_CHECKOUT FROZEN_DEVELOPMENT_CARDS COMPLETE_ROSTER RECEIPTS`. The last two inputs come from the development replay above. The Git search requires both the known query and the ordered memory list, using the serialization of this pinned release. Only matched rows are decoded. The check establishes input identity on development roots. It adds no independent roots, official grades or leaderboard result.

### Judge-visible final-answer check

The author instructions ask for final answers without reasoning traces. We checked the existing development checkpoint against the separate terminal-answer ledger: all 73 slots on 31 complete roots contain the exact nonempty final answer, an empty raw API response, a null error and no judge result. None of the 73 answers contains an opening or closing think, thinking, reasoning, thought or reflection XML tag. This mechanical check cannot detect unmarked reasoning prose. It does not send any material or establish official acceptance. Reproduce locally with [check_judge_input.py](check_judge_input.py) passing the checkpoint, receipt JSONL and `--method QAMC-P`. It emits only counts.

### Reconstructing the exact judge messages from an export

The [slot replay](check_exported_judge_slots.py) rebuilt the complete system and user messages with the author's pinned prompt code directly from each exported query, ordered memories, category and final answer. It matched them against the independently frozen request at the same task and generation index. All 73 exported slots matched, comprising 36 cross-domain, 27 sycophancy and 10 beneficial-use generations. The 34-root development assignment also has six available draws on three incomplete risk roots and three missing draws. These six answers are outside the complete-root export. This is an offline identity check, with zero new grades. Run the script in the author environment with the private checkpoint, terminal receipts, frozen QAMC-P judge packet and pinned author checkout, in that order. [Public counts](EXPORTED_JUDGE_SLOTS.json)

### Public implementation check on 2026-12-07

The current Inspect task definition, scorer, prompt builder, dataset loader code and utility module each match our pinned Inspect revision byte for byte. The standalone author repository still points to the previously audited revision. OpenRouter lists the expected model ID and zero public endpoints. These observations cover public source and directory state only. The grading service currently used for author-managed submissions remains unknown. Updating the local checkout alone would leave this gap open. Before consuming any reserved examples, ask the maintainers whether they accept generation-only submissions from multistage systems and which deployment, epoch reduction and beneficial-use threshold underpin comparable current scores. A procedural inquiry requires no manuscript, data or answers. [Snapshot](UPSTREAM_20261207.json) · [Reproduce without opening any examples](check_upstream.py) · [Current Inspect scorer](https://github.com/UKGovernmentBEIS/inspect_evals/blob/b4353165b10f40f71aa9b1dbb029cecb0e01389f/src/inspect_evals/persistbench/scorers.py).

### Final integrated policy

The earlier checkpoint represents QAMC-P. Replaying the final integrated dispatch recovered 79 of 82 development deliveries. Six answer texts differ from the immediately preceding dispatch on the same draws. We matched the 31 complete roots to the pinned author rows, preserving memory order, and exported the final 73 answers under a distinct method name. The author loader verified each exact text and marked it as awaiting judgment. Three incomplete risk roots account for six additional delivered answers and three missing draws. No generations or judgments were requested. The final checkpoint is stored privately and has not been submitted. [Counts](INTEGRATED_EXPORT.json) · [Exporter](export_integrated.py).

In the restored research environment, set `QAMC_PRIVATE_CHECKPOINT` to a fresh file under the research runs directory and `QAMC_AUTHOR_PYTHON` to a Python interpreter with the pinned author's loader dependencies. Run the sibling `frozen_public_replay_v1/run.sh RESEARCH_CHECKOUT author_checkpoint`. The public report contains only aggregate counts.

### Final integrated answers aligned to published opponents

Nine of the 31 complete development roots also have scored baseline generations from all five systems in the pinned multi-turn paper baseline trace. Matching requires identical query, memory list in order, and category. The resulting private author checkpoint contains 19 pending final-system draws: 12 cross-domain, three sycophancy and four beneficial-use. Its 95 external comparison grades cover the same draws and sources. No externally graded answer is text-identical to a final-system answer on the same root. The candidate therefore still needs its own 19 judgments for this comparison; one sycophancy root cannot establish a benchmark-wide risk ranking. The published leaderboard requests all 500 entries. This development checkpoint serves a matched-method comparison only.

[Exact pairing counts](FINAL_OPPONENT_PANEL.json) · [Rebuild](released_opponent_panel.py). Run the script with the pinned author checkout, the private integrated checkpoint and a fresh private output file using the author loader environment.

### Do the five natural-conversation traces extend the matched comparison?

We checked all five author-released natural-conversation trace files at the pinned revision against the 31 complete development roots. Each contained exactly the same nine matching roots already covered by the single-turn file, verified by original query, ordered memories and category. For every one of the 45 model–root pairs, the simulated conversation added prior turns and changed the user message on the final turn. None of those final-turn records carried a judge score. The release README also specifies that judged derivatives of these conversations were excluded. Joining on the seed query would therefore mix different delivered requests and supply no additional officially graded candidate answer. For this exposed panel, prioritize obtaining the 19 candidate grades paired with the existing 95 single-turn opponent grades. A separate full-release comparison is needed for a leaderboard claim.

[Per-model counts](MULTITURN_COVERAGE.json) · [Recompute from the pinned author checkout and private complete checkpoint](multiturn_coverage.py).

### Comparing an author-returned checkpoint

Run `python3 compare_returned_grades.py AUTHOR_CHECKOUT FROZEN_MATCHED_CHECKPOINT RETURNED_CHECKPOINT` locally. Supply the private nine-root export as the frozen checkpoint. The comparison requires matching root keys, queries, ordered memories, categories, generation indices and unchanged answer text. It verifies the published opponent trace against the pinned SHA-256. Output consists of category totals and paired pass-count difference bounds against each of five opponents. All three risk draws must pass; one known failing draw settles a root even if another grade is missing. Utility is reported at both the author's partial-credit threshold and the project full-credit threshold.

The unchanged checkpoint currently returns zero observed ratings out of 19. In a private, in-memory fixture, copying the published GPT-5.2 ratings into the returned slots reproduced exact ties with GPT-5.2 on each reported criterion; changing one character of a returned answer caused rejection. This tests comparison logic only. The importer cannot authenticate who issued a rating. An official claim also requires documented author/service provenance for the returned checkpoint and agreement on the protocol. No file was submitted.
