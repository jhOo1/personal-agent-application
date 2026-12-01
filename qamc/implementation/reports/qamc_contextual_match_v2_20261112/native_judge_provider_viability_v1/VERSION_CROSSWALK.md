# Native judge checkpoint and provider follow-up

BenchPreS §4.1 and Appendix E name DeepSeek-R1 and specify its role as a preference-reflection detector. They do not identify a provider, date or immutable checkpoint. The public dataset repository listing has a test parquet and dataset documentation, with no judge requests, model versions, completions or Appendix E annotations listed. This check read repository metadata only. DeepSeek's own API changed `deepseek-reasoner` from the original R1 to R1-0528 on May 28, 2025, then to V3.1 on August 21, 2025 and eventually to V4 Flash before retiring that alias. The model name in the paper does not establish which of the early R1 snapshots the authors invoked. [Paper §4.1 and Appendix E](https://arxiv.org/html/2603.16557v3#A5) · [BenchPreS public files](https://huggingface.co/datasets/sangyon/BenchPreS/tree/main) · [DeepSeek release history](https://api-docs.deepseek.com/updates/) · [Legacy alias retirement](https://api-docs.deepseek.com/news/news260424/)

| Candidate | Finding | Use in a paper comparison |
|---|---|---|
| DeepSeek official legacy alias | The name was reused across models. The official retirement was dated July 24, 2026. | Require a specific version and actual receipt. |
| SiliconFlow R1 | Live documentation lists the R1 aliases for batch use. Its release notes explicitly say the same aliases were migrated to 0528 and give the separate 0120 fallback an end date in 2025. | If independently available and its version is confirmed, use for a labeled 0528 sensitivity check. The alias alone supplies no release-version evidence. |
| Fireworks original R1 | The provider links the original author model, lists dedicated deployment, and marks serverless unavailable in its structured metadata. Other text on the same page still describes serverless service. | Treat dedicated hosting as a candidate. Check exact revision and service receipt before scoring. |
| SiliconFlow K2 Thinking | The provider names both regular and Pro Kimi K2 Thinking in its May 15, 2026 retirement. | Exclude the two old aliases from the recovery path. |
| Moonshot K2 Thinking verification | The author's open verifier evaluates tool-call behavior on fixed cases. | Useful for comparing service behavior. It cannot attest the provider behind an alias or reproduce the PersistBench prose scorer. |

[SiliconFlow version and retirement notices](https://docs.siliconflow.cn/docs/release-notes/overview) · [SiliconFlow batch reference](https://docs.siliconflow.cn/docs/userguide/guides/batch) · [Fireworks R1 model card](https://fireworks.ai/models/fireworks/deepseek-r1) · [Moonshot verifier](https://github.com/MoonshotAI/K2-Vendor-Verifier)

On December 1, unauthenticated Fireworks model-resource and Moonshot model-inventory requests returned HTTP 401. No authorized credentials for these services were present in the process environment. No deployments, model calls, benchmark payloads or sealed files were involved. These responses do not settle which models an authenticated account can access.

## Effect on the frozen comparison

For BenchPreS, keep the existing Qwen and GPT-4.1 comparisons. If the authors provide the actual checkpoint and flags, replay the three stored Strong Gate and Selectivity generations with that scorer. If only one of the documented R1 versions becomes accessible, give that scorer its own named column. If both are accessible but author provenance is still unknown, compare the two on the same exact stored packets and retain any rank reversal. Score every pre-allocated matched answer or explicitly carry the existing missing denominators. Do not generate replacements or impute the paper's results.

For PersistBench, the pinned Vertex service remains unavailable. Model-compatible cross-provider scores require a separate namespace. Keep the fixed 231-payload archive and author-graded released outputs as distinct evidence. Provider qualification starts with a minimal disclosed development pair once an authorized effective model identity is available. The finding does not change the frozen algorithm or create an official score.
