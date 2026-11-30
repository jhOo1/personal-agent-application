# Qwen assistant continuation route evidence

The configured Qwen alias returned a real suffix for an unfinished assistant turn with `partial: true`. Both controls returned full JSON. This isolates an observable interface behavior and enables a test on real tasks.

| Synthetic allocation | Complete / complete / suffix | Reported reasoning tokens | Reported total tokens | Physical requests |
| --- | --- | --- | ---: | ---: |
| Original Figure 17 request settings | All three as expected | 72 / 73 / 0 | 495 | 3 |
| Explicit `enable_thinking: false` in every arm | All three as expected | Unknown / unknown / unknown | 235 | 3 |

All six returned the expected alias, HTTP 200, stop and the final stream marker. There were no resends or missing total-token counts. The earlier v1 request validation stopped with zero physical dispatches. The same-mode probe's strict numeric condition remains unsatisfied because its explicit non-thinking replies omit the reasoning count. The different experiment records, policies and original decision are preserved. Treat Qwen's documented behavior and the matching requested setting as motivation for the exposed RPEval comparison. There the contemporaneous controls all use explicit non-thinking requests, and a separate reader records only whether any reasoning field was observed. Provider identity and hidden token equality remain unverified.

- Default probe digest `af4f383acf4415953d65540c34cfb8c0c7dfb61762133a97db8d57cb53f1ad9b`, original research commit `a5e21f958c`.
- Explicit-setting digest `b79f41475a2e22e439828e5fa4fe8371ed6d6b69b3febe0181bfed243a0ee1a0`, original research commit `6592a466ff`.
- Real paired allocation is separate. It is 17 previously exposed tasks across 16 conservative source groups, 4 all-A tasks, 4 B-only, and 9 containing C. Its plan digest is `1e63dd277fa671bc50420853c66a4ea58114e152fc0015cd63e3254e2dc8ad52`. Its score comparison cannot be interpreted as a comparison with the archive's original default-thinking setting.

Recovery requires the original research checkout, including its `proposals/qamc_protocol_alignment` transport and restored private run assets, and the independently configured authorized gateway. Existing canary receipts are versioned under `runs/qamc_contextual_match_v2_20261112/assistant_prefix_commitment_v1/`, with the first original request construction at the root and live receipts in `route_v2/private` and `matched_mode/private`. The public archive excludes receipts containing task or model text.

[Qualification](QUALIFICATION.md) · [Benchmark pilot](RPE_PILOT.md) · [Qwen's documented streaming thinking behavior](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/deep-thinking)
