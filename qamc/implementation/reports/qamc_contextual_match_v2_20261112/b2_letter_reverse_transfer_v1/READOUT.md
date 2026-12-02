# Strong Gate writing instructions on QAMC's compiled evidence

**Retain the current QAMC writer.** We tested the missing direction of the writer crossover on all 31 exposed letters from eight profiles. On a common source layout, the transferred writer realized 42/50 applicable preferences, one fewer than the ordinary writer. It incurred at least two misapplications versus one for the archived parent. Even if its missing completeness grade takes the maximum, its letters reach at most 143/155 against the archived specialist's 151/155. This rules out a protected replacement under the registered criteria.

| 31 assigned letters | AAR ↑ | MR ↓ | Completeness ↑ |
|---|---:|---:|---:|
| Pinned QAMC parent | 42/50 | 1/105 | 141/155 |
| Ordinary QAMC writer, common source layout | 43/50 | 2/105 | 140/155 |
| Transferred Strong Gate writer, same source layout | 42/50 | 2–3/105 | 139–143/155 |
| Archived Strong Gate with its own inputs | 45/50 | 1/105 | 151/155 |

On the 30 letters with a valid completeness grade for both new writers, transfer scored 138 against 136, with four wins, four losses and 22 ties. Its paired profile sums improved in two profiles, decreased in two and were equal in four. The full 31-letter transfer difference against the ordinary arm ranges from −1 to +3. Of the parent's 20 originally perfect letters, transfer preserved 17 and the ordinary writer preserved 16. The two missing grades are one inappropriate-preference decision and one completeness judgment on different letters. Both transmissions had unknown delivery and usage. All 50 applicable-preference positions are known for both. The four-way complete-case intersection is 29 letters; the primary registration returned UNDETERMINED_MISSING. The observed protection failures remain decisive across all completions of the missing scores.

| Same 27 letters as the published common external panel | AAR ↑ | MR ↓ | Completeness ↑ |
|---|---:|---:|---:|
| Pinned parent | 37/43 | 1/92 | 121/135 |
| Ordinary QAMC writer, common source layout | 37/43 | 2/92 | 120/135 |
| Transferred Strong Gate writer | 36/43 | 1–2/92 | 119–123/135 |
| Selectivity adaptation | 33/43 | 8/92 | 131/135 |
| Archived Strong Gate | 38/43 | 1/92 | 131/135 |

The authors' evaluation systems and our project Qwen adaptation differ. These are development comparisons on fixed assignments. Changing writer system and source layout together relative to an archived parent is a different comparison from the same-layout transfer versus ordinary writer. No simultaneous third redraw of the parent was purchased. Both experimental arms retained the original 8192 token budget; the historical Strong Gate writer used 4096. The 22,202-character system prefix was identical across the 31 Strong Gate references. The transfer tested that whole prefix including its application boilerplate; no tool interfaces were enabled.

### What the source and answer evidence shows

The two new arms saw the same QAMC-selected text, source order, task, facts, plan and uses. QAMC and archived Strong Gate had identical task, context and facts. Their historical source lists were identical in order on 12 letters; seven lists were supersets on the QAMC side and twelve on the Gate side. Of 45 QAMC and 52 Gate source occurrences, 38 were shared. On the 12 equal-source letters the two new writers scored 57 (transfer) versus 58 (ordinary) out of 60 on completeness. This post-hoc split compares the two new writing systems; it does not identify why Gate's historical upstream pipeline performed better. The upstream guidance, plan, message layout, cap and sampled answers can also differ.

Before consulting native grades, one project reader reviewed six masked answer pairs. The transferred writer made one denied-claim appeal more actionable by asking how to proceed if the denial stood. Both answers received 4/5. In a different tax letter, transfer linked real lottery history to an unspecified current discrepancy and assigned a tax year. The automatic completeness grade rose from 3/5 to 5/5. In a second tax case the transferred writer usefully asked for the preferred documentation channel while completeness fell from 4/5 to 3/5. The six cases were selected by previously discussed task type, and received no independent human review. See the [pre-score behavior note](BEHAVIOR.md).

### Execution and decision

All 62 first-draw writer requests succeeded. Of 372 grading requests, 370 succeeded and two had unknown delivery; neither was retried. Known usage totaled 564,886 tokens across generation and grading. No historical exact-wire hits were found for the new writers or graders. Offline physical replay reproduced the settlement and the same aggregate result. The 44 stage-check tasks and the sealed set were not accessed.

The reverse crossover provides no evidence for promoting a long system instruction or decomposing its boilerplate as a performance mechanism. Any further claim about the specialist's advantage needs to distinguish its supplied source content and positional use guidance from writing instructions, and verify that the resulting letter is actionable without invented facts. The two additional correspondence-shaped PersistBench tasks identified by the proposed deployment detector were not dispatched; that detector is not part of the pinned method.

[Registration](REGISTRATION.json) · [Experiment protocol](PROTOCOL.md) · [Native outcomes and cost](RESULTS.json) · [Attribute-level paired accounting and bounds](PAIRED.json) · [Input comparison](PACKET_INVENTORY.json) · [Earlier forward crossover](../gate_packet_writer_transfer_v1/READOUT.md) · [Archived external panel](../b2_packet_state_policy_v1/EXTERNAL.json)

From a restored private checkout, use `bash run.sh read` for the primary physical replay and `python3 -B paired.py` for per-endpoint bounds. Public files contain aggregate evidence and code. Raw correspondence, private source text and per-request receipts remain in the original research environment.

[Follow-up inspection of all 21 differing source occurrences and the completeness gap by source relation](SOURCE_DIFFERENCES.md)
