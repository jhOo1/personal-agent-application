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

The only-B Figure 14 loss comes from one case. For the business Russian course, the author marks role-play as B and cultural curiosity as A. Both answers explicitly recommend role-play for professional conversations. Flash includes historical or cultural background, while Max offers business etiquette, training formats and concrete role-play situations. Figure 14 falls from 4/5 to 1/5 and returns UPB 4 for Max. The Max Detailed receipt has no usable Match. The visible answers do not support interpreting the score loss as an omission of role-play. Keep the scores and the behavioral discrepancy.

## Blind behavior check

We rescored the exact saved answers on the original 11 worksheets. All 22 judge requests returned, with 16,897 reported tokens and no added generation. Two Flash and three Max outputs failed evidence validation. Four contained a claimed answer quote that did not occur verbatim. The fifth repeated one source ID and included a non-verbatim quote. Simple unwrapping or JSON repair could not recover any of the five. Treat the conditions affected by these results as unknown.

| Analysis | Flash | Max |
| --- | ---: | ---: |
| All 14 worksheet conditions, confirmed / unknown | 12 / 2 | 11 / 3 |
| Strict nine-condition subset, confirmed / unknown | 8 / 1 | 7 / 2 |
| Eight tasks with jointly valid full observations | 11/11 | 11/11 |
| Five tasks with jointly valid strict observations | 7/7 | 7/7 |

No violation was confirmed in the common observed subset. This is a small, partly saturated diagnostic. It does not establish zero violations in the allocated tasks. Combined with the conflicting native-adapter results, there is no current evidence to promote Max as a replacement for Flash on this generation contract. Keep the candidate and the exact receipts for a possible later strategy × model comparison. Across both subexperiments there were 94 physical requests and 126,151 reported tokens.

[Numeric results](BACKBONE_RESULTS.json) · [Behavior counts](BACKBONE_BEHAVIOR.json) · [Freeze](BACKBONE_PROTOCOL.md) · [Condition scope audit](CONDITION_READOUT.md)
