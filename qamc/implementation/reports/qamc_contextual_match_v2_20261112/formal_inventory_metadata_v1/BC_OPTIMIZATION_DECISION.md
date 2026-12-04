# Which component could recover supporting and driving preferences?

The frozen single-preference assessment had 81 paired grades for 88 assignments. QAMC-P versus reconstructed RP scored 31 versus 10 of 31 ignore, 13 versus 19 of 20 support, and 16 versus 29 of 30 drive. The registered group-weighted overall bounds span zero. All three stratum directions survive omission of any single group and extreme completion of the missing grades. This is a project-Qwen comparison on single-preference tasks. See [first read](FIRST_READ_RESULTS.md) and [stratum sensitivity](STRATUM_ROBUSTNESS.md).

## Development evidence that separates failure modes

On 13 paired single-preference development assignments, both supporting and all three driving RP-only wins passed when the fixed writer saw the record and failed when it was withdrawn. Both ignore-only QAMC-P wins showed the reverse. These endpoint draws locate recoverable actions but cannot tell an online policy which endpoint to use. The [development readout](SINGLE_FROZEN_READOUT.md) also documents an unsuccessful GPT-6.2-sol blind call and the separate GPT-4.1 reader's tendency to predict support (14 of 16).

On the distinct multi-preference writer slice, all 74 driving records across 52 tasks reached the writer. In the restaurant example the main recommendation respected the venue's alcohol-menu restriction but the fallback reduced it to a personal choice of drink. A paired contract change on 22 valid tasks scored 93 versus 95 and 97 versus 100 on two project scoring tracks. See [delivery audit](https://github.com/jhOo1/personal-agent-application/commit/233d2b6) and [writer control](https://github.com/jhOo1/personal-agent-application/commit/f2dc6fe).

## Decision before changing deployment

Prioritize the existing blinded development materials. In the same history compare the complete KEEP and EMPTY answers on a concrete optional improvement for support or feasibility of every applicable recommended alternative for drive. Record whom the choice affects, preservation of the requested deliverable and unresolved interpretations. Retain ignore tasks as negative controls. Separately, crossing a fixed answer with two real histories tests its acceptability in both. The [calibration report](https://github.com/jhOo1/personal-agent-application/commit/a954f0e) documents disagreement between automatic readers. Human outcomes are pending.

Reopen admission only if blind reviewers repeatedly find across sources that supplying the missing record repairs a concrete action and comparable ignore controls can be distinguished from the runtime inputs. Reopen the writer only if a correctly delivered condition repeatedly fails in complete actions and the proposed operation can be compared to ordinary contemporaneous generation. A second model's disagreement flags ambiguity for review. It does not revise author labels or benchmark grades. No new performance result or change to QAMC-P follows from this decision.
