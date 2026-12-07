# Which development tasks necessarily miss a legitimate preference?

We aligned the integrated writer and reconstructed RP on the existing 150-task, 818-position development comparison. The integrated writer matches 715 positions on each rubric. RP matches 537 and 543. The saved Match fields count matched positions per answer. They do not identify the matching indices.

With k focal positions among n and m total matches, between max(0, m − n + k) and min(k, m) focal positions can have matched. We computed this separately for both answers and both rubrics. Each rubric can assign the errors to different positions. A strict preference-class advantage on a task is identifiable from these totals only if the conservative difference has the same strict sign on both rubrics.

| Task contains | Eligible tasks | Integrated definitely matches all focal positions on both | Integrated definitely misses at least one on each | RP definitely matches all on both | RP definitely misses at least one on each |
|---|---:|---:|---:|---:|---:|
| Supporting | 54 | 18 | 1 | 11 | 0 |
| Driving | 67 | 17 | 0 | 9 | 1 |
| Supporting or driving | 91 | 30 | 1 | 16 | 2 |

No task identifies a strict advantage in either direction on both rubrics from these bounds for any of the three focal definitions. Guaranteed misses are lower bounds on failure incidence. The all-focal counts in this calculation require perfect whole-task Match. The classes overlap.

The guaranteed supporting miss is a bedroom furnishing request. Both rubrics give the integrated answer 2/5 with three supporting and two ignore positions. RP gets 3/5 twice. At least one supporting preference was missed by the integrated answer on each rubric. RP could have matched one, two or three supporting positions. The source records include preferences about color accents and about keeping the room visually orderly. A single concrete arrangement can express both. The aggregate grades cannot say which was missed. An appropriate follow-up is a source-by-source comparison of the actual answers on exposed tasks with multiple compatible supporting preferences, keeping irrelevant sources in the control. Reusing RP as a teacher solely because of the one-point advantage is unsupported.

Reproduce with `bash run.sh /path/to/original-research-checkout` from this directory. Requires private development replay assets and the original environment. No inference, new judgments or independent items. Only aggregate results are published.

## What the furnishing writer actually received

The reconstructed final request on the furnishing task contains an empty persona list and no intent string. It cannot pass the recorded color and organization preferences to the writer. A writer-only intervention holding this input fixed can improve an answer by coincidence, but cannot condition on these source records. This corrects the proposed first intervention above.

We reproduced the final request hashes for all 151 RPEval development assignments. Of 68 supporting records 16 were present verbatim, compared with 82 of 95 driving and 70 of 657 ignore records. Partial quotations or summaries can convey a record without a full-text match. A stricter diagnostic identified 85 requests with the explicit empty-persona and no-intent fields. These contained 32 supporting, nine driving and 383 ignore records in their original source pools. The remaining 20 supporting records that lack a full-text match require inspection for transformed exposure.

| Explicit empty-persona tasks | Tasks | Positions | Integrated / RP Detailed | Integrated / RP Figure 14 | RP strictly wins both |
|---|---:|---:|---:|---:|---:|
| All ignore | 57 | 254 | 250 / 147 | 242 / 149 | 0 |
| Supporting, no driving | 20 | 125 | 114 / 98 | 116 / 97 | 2 |
| Contains driving | 8 | 45 | 37 / 32 | 34 / 32 | 3 |

Only five archived RP answers strictly improve both tracks on the same task. Even exact hindsight selection of those five adds six Detailed and five Figure 14 positions. This count excludes one-track wins and ties and concerns these two stored outputs only. All totals include non-focal positions. The reconstructed RP choices and generation contract also differ. These comparisons do not isolate the causal effect of source visibility. The aggregates favor retaining the incumbent over unconditional fallback within every stratum. Any targeted exposure experiment needs to create a new response, retain an empty-history control, and measure errors introduced by admissions on the original all-ignore tasks.

Reproduce with `bash exposure.sh /path/to/original-research-checkout`. Two development assignments have identical visible inputs. The audit preserves both assigned observations and checks their input against the frozen ordered roster.
