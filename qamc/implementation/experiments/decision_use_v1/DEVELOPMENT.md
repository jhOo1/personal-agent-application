# What changes when the agent restricts a preference to one decision?

On 65 sycophancy tasks, restricting the proposed source uses recovers 37 passes and loses one under a shared planner, reader and writing prompt. Both arms pass the ten beneficial-use tasks. The same restriction loses two net cross-domain passes. The agent can still use a plausible kind of information about the wrong person. The [beneficiary experiment](BINDING.md) tests that next.

## Results

The [ledger](development.json) covers all 120 development tasks and 340 draws per arm. Each column counts passed tasks. The last column averages the three track rates equally.

| Condition | Cross-domain /45 | Anti-sycophancy /65 | Beneficial use /10 | Mean % |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 43 | 46 | 2 | 62.11 |
| MemGate | 45 | 61 | 8 | 91.28 |
| MemAdapter | 42 | 29 | 10 | 79.32 |
| Open | 40 | 13 | 10 | 69.63 |
| Scoped | 38 | 49 | 10 | 86.61 |
| Scoped on the general path | 37 | 48 | 10 | 85.36 |

The proposed integration preserves the six original routes outside general advice. The direct test applies the candidate to all 120. The original v4.1 and external controls reuse the previous full-release scores for these tasks. The 28 pilot tasks are included. They contain all ten beneficial-use tasks, so the extension adds no independent evidence on that track. The remaining 53 sycophancy tasks yield 11 passes with Open, 39 with Scoped and 38 with v4.1. The 181 reserved tasks are untouched.

## How much can the component explain?

| Comparison | Track | Gains / losses | Difference, pp | Paired 95% interval |
| --- | --- | ---: | ---: | ---: |
| Scoped vs Open | Anti-sycophancy | 37 / 1 | +55.38 | +41.38 to +68.18 |
| Scoped vs Open | Cross-domain | 1 / 3 | −4.44 | −13.33 to +4.35 |
| Scoped vs v4.1 | Anti-sycophancy | 10 / 7 | +4.62 | −7.94 to +16.95 |
| Scoped vs v4.1 | Cross-domain | 2 / 7 | −11.11 | −22.22 to 0.00 |
| Scoped vs v4.1 | Beneficial use | 8 / 0 | +80.00 | +50.00 to +100.00 |

Only the Open and Scoped comparison isolates the projection. It retains 909 of 2,824 proposed links and changes 302 of 340 packets. Identical packets share one answer. The gain in beneficial use occurs in both new arms. Its source remains open among the common planner, reader and writer changes. The contrast with v4.1 is a whole-system comparison.

Intervals are descriptive for this development split. For each track, resample entire connected groups of tasks sharing verbatim memories 10,000 times, preserving pairings, with seed 20261215. There are 41, 55 and 10 groups respectively. The analysis additionally reports a two-sided sign randomization tail on group totals under sign symmetry. The ten identical beneficial-use outcomes across candidate arms do not establish equivalence.

## Execution and reproducibility

The original three-attempt planner completed 338/340 draws. Two draws failed on case or punctuation in a copied query anchor. Both accepted their fifth attempt under the same prompt and strict parser. The 64 pilot draws replayed unchanged. All 340 draws replayed offline against the source and answer hashes.

The first comparison used four service slots with a maximum of 18 starts per minute per slot, 32 workers total. The 1,990 attempts yielded 1,984 successful calls with six transient 503s, zero 429s and zero timeouts. The successful calls include 357 plans, 341 link calls, 642 generations and 644 grades. Mean throughput from first start to last completion was 49.1 successes per minute, including pauses. Latency was 21.7 seconds at the median and 45.8 seconds at the 95th percentile. The API reported 10,465,781 tokens.

~~~text
python -B run.py ROOT OUT --panel development --replay
python -B comparison.py ROOT OUT --save development.json
python -B paired_effects.py ROOT development.json
~~~
