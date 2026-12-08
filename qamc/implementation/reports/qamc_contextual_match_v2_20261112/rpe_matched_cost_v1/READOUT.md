# RPEval inference cost on the exact main-table roster

The comparison uses the same 35 exposed development tasks and 177 preference positions as the RPEval main table. QAMC and reconstructed RP ran in the same window. The MemAdapter deployment ran later on the same gateway reference. Each method retains its own writer, prompts, caps and number of calls. All grades use the project Qwen Detailed and reconstructed Figure 14 templates.

| Method | Answer-generation calls | Reported generation tokens | Detailed Match / 177 | Figure 14 Match / 177 |
|---|---:|---:|---:|---:|
| QAMC | 114 | 546,938 | 159 | 156 |
| Reconstructed RP | 105 | 656,119 | 99 | 99 |
| Adapted MemAdapter | 105 | 919,502 | 70 | 73 |

Generation includes reached model-call stages that prepare and write an answer. The counts exclude the graders, earlier prompt development and preprocessing that made no model calls. All 324 generation receipts were successful, report token usage and record zero retries. The QAMC token total is lower by 16.6% against RP and 40.5% against MemAdapter, while QAMC uses nine additional calls against either method. This measures recorded tokens and calls across the reached pipeline. No latency, billed cost or hardware equivalence is inferred.

| QAMC compared with | Fewer tokens | Fewer tokens, ≥ on both templates | Fewer tokens, > on both templates | Median token difference |
|---|---:|---:|---:|---:|
| Reconstructed RP | 22/35 | 22/35 | 17/35 | −3,697 |
| Adapted MemAdapter | 27/35 | 27/35 | 21/35 | −13,250 |

QAMC uses more tokens on the other 13 tasks versus RP and on the other eight versus MemAdapter. It uses fewer requests on 22 tasks against either comparator, more on 12 and the same number on one. Costs vary by task even though each baseline has a fixed call count. These are observed costs of the compared policies on this exposed panel.

The private replay binds the frozen task roster and predecessor, checks that each generation unit and request matches the manifest, parses the archived MemAdapter grades with the original parser, and verifies exact agreement with the public matched scores. The public replay recomputes the totals and paired comparisons from anonymous counts. No new inference or reserve access. Run `python3.12 replay.py` here, or `bash export.sh /path/to/qamc-contrastive` with the restored research archive.

[Anonymous cost rows](ANONYMOUS_COSTS.json) · [Computed result](SUMMARY.json) · [Contemporaneous QAMC/RP run](../integrated_fresh_rpeval_v1/READOUT.md) · [Later MemAdapter run](../rpe_memadapter_fresh_external_v1/READOUT.md)
