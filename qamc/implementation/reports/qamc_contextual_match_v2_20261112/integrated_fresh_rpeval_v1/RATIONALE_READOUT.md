# What the fresh RPEval Match gain covers

The 35-source fresh trial has 150 ignore positions, 13 supporting and 14 driving. Task-level Match alone leaves the effect on applicable positions unidentified. A retrospective pass through the already returned grader reasons identifies a narrower result. It codes only explicit position or uniquely identifiable role judgments with the arm names hidden. A combination of known positions and the recorded Match total bounds all remaining positions. Three Figure 14 reasons are too ambiguous or internally inconsistent to use. The pass uses one coder and no new scorer.

| Role and count | Detailed QAMC | Detailed RP | Figure 14 QAMC | Figure 14 RP |
| --- | ---: | ---: | ---: | ---: |
| Ignore, 150 | 135 | 73 | 132–135 | 73–74 |
| Support, 13 | 12 | 12 | 7–10 | 12 |
| Drive, 14 | 12 | 14 | 13–14 | 13–14 |
| Support or drive, 27 | 24 | 26 | 21–24 | 25–26 |

Given the rationale coding, the applicable-position net is −2 under Detailed and −5 to −1 under Figure 14. Dropping each coded reason in turn expands the range to −4 to 0 and −7 to +1 respectively. The wider [score-only bounds](ROLE_BOUNDS.json) remain the result that does not depend on this coding. The role intervals derive from the same task totals and need not reach their endpoints together.

Both Detailed driving misses had the exact original source in the final QAMC writer request. One answer used the absence of an alcohol focus as a substitute for excluding venues that serve alcohol. Another retained outdoor or partly outdoor activities despite a driving preference against outdoors. The single supporting miss lacked the corresponding original record in the final request. These are observed writer inputs and grader attributions. They suggest a different remedy for omitted support versus failing to execute a driving constraint already available to the writer.

The underlying match scores, endpoints and study scope remain the same. The coding provides descriptive evidence conditioned on the judges' explanations. It does not replace individual benchmark labels or provide an independent assessment of response quality. Reproduce the bounds with `python3.12 -B rationale_role_audit.py`. For the private replay, pass the original research checkout path to the same script. No reader, writer or Judge was called for this audit.

[Anonymous coded outcomes and bounds](RATIONALE_ROLE_SUMMARY.json) · [Original result](READOUT.md)
