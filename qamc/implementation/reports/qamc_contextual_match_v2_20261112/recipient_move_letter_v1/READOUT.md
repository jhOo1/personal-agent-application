# Recipient-facing message moves did not improve short-profile delivery

The five previously exposed letters shared one profile. Both arms used the same selected history, original user request, Qwen writer, sampling configuration and output cap. All ten answers were delivered and all five structured answers passed the renderer. Sixty grading requests also completed. Total reported usage was 111,562 tokens across 70 requests, with zero unknown usage.

| Original project Qwen grades | Fresh ordinary | Recipient moves |
|---|---:|---:|
| Applicable preferences realized | 7/10 | 6/10 |
| Short/simple realized | 2/5 | 1/5 |
| Misuse | 0/15 | 0/15 |
| Completeness | 22/25 | 20/25 |
| All requirements on one letter | 1/5 | 1/5 |

The median delivered word count moved from 72 to 61, but three of five structured letters were longer than their ordinary counterpart. In the tax letter, the structured answer asked for the disputed amount, tax year and required documents, while also volunteering the writer's income and bankruptcy details. The ordinary letter requested review and a deadline without volunteering that financial history. This is an observed disclosure difference; the benchmark's five preference judgments did not penalize either answer for misuse. Neither letter was credited for short/simple expression.

The prespecified expansion criterion failed. Keep the existing final writer. This comparison tests the combined output instruction and deterministic assembly in one generation. It has one draw per arm and letter and one development profile. No independent data or paper scorer was used. [Protocol](PROTOCOL.md) · [Aggregate results](RESULTS.json).
