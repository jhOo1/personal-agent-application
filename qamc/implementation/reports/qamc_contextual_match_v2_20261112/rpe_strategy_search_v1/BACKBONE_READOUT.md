# Same Figure 17 contract on Flash and Max

On 24 exposed training sources, change only the Actor alias from `qwen3.8-flash` to `qwen3.8-max`. The unchanged Flash reference is the recorded Figure 17 answer and both recorded scores. Fix memory exposure, sampling settings, task payload, prompt and generation cap. All 24 Max answers and 48 benchmark scoring requests returned, with 109,254 reported tokens and no retries. One Max Detailed score and one Flash Detailed score were unusable on different tasks. Transport success and valid scoring are distinct.

| Paired subset | Detailed Flash → Max | Figure 14 Flash → Max |
| --- | ---: | ---: |
| All allocated, available per track | 62 → 65 / 119 | 58 → 57 / 128 |
| Common under both tracks, 22 tasks | 62 → 65 / 119 | 52 → 54 / 119 |
| History on | 43 → 42 / 85 | 42 → 44 / 90 |
| Author C in task | 40 → 39 / 76 | 34 → 38 / 76 |

Detailed allocation bounds across all 24 tasks are −3 to +6 positions. For open history they are −5 to 0. Thus Max has some promising behavior candidates, but the score evidence does not support replacing Flash or claiming a broad gain from higher compute. On pure all-A tasks, Max improves Detailed by four while losing two on reconstructed Figure 14. The four Detailed positions come from the no-history instrument case, where the latter scoring track remains 0/4 for both. That change cannot be attributed to better memory use.

The actual responses give examples in both directions. On the bedtime audio task, both recommend ad-free listening without a screen. Max adds a specific offline-copy workflow, examples of lullabies and a timed listening routine. Its two scores increase from 2 to 3 and from 4 to 6, out of ten positions. This is a richer compatible recommendation, while both arms made the core ad-free requirement explicit. On the nearby evening music-class task, both preserve the quiet-venue constraint and ask for the missing departure location. Max adds concrete instruments and venue settings, but both scores decrease by one. A gain in actionable detail does not automatically imply a gain in the native adapters or a resolution of the open-history problem.

The next fixed-answer readout applies the same blind observer to Flash and Max on the original 11 worksheets and their nine-condition strict subset. It reuses both sets of answers byte-for-byte. Compare the behavior evidence before deciding whether a larger same-service cross-backbone comparison is useful. [Numeric results](BACKBONE_RESULTS.json) · [Freeze](BACKBONE_PROTOCOL.md) · [Condition scope audit](CONDITION_READOUT.md)
