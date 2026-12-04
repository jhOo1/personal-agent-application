# Replay from the public task and fixed memory

RPEval entries below describe the historical mixed-grader archive. For the corrected Qwen comparison and its scope see the [scoring correction](JUDGE_IDENTITY_CORRECTION.md).

The runtime now builds requests from the task and fixed sources. The caller supplies first-draw model responses through one callback. The task-level dispatcher delegates other tasks to the existing grounded generator. On the specialist path a validated IPE ranking opens history if any source ranks C first. An open branch prepares a task plan and a scoped evidence packet. A nonempty packet goes to the compact writer. An empty packet on the open branch uses MLE and IPE rank fusion for the native writer. A closed branch goes directly to the native writer without history. Runtime tie resolution uses a constant empty task identifier.

On the previously exposed RPEval development inventory, replay matched the final writer request and returned archived text for **141 of 145** specialist assignments. This includes 76/76 closed-history, 63/64 compact and 2/5 open native assignments. Three open native requests differed from the reconstructed archive. One compact packet differed in its history and assigned uses. All four are unknown for cold-runtime performance. No fresh model calls were made.

The seven-method comparison separately has 145 common scored tasks and 787 preference positions. Three unmatched requests fall on this comparison. Assigning each unknown position either zero or full credit gives **658–675 Detailed** and **657–674 Figure 14**. Both histories pass on both scoring tracks for **34–38 of 106** development pairs. These are worst/best missing-data bounds, not confidence intervals. Other routed paths retain their archived grades. The earlier dispatcher’s 672/671 and 35/106 are archived-endpoint results. Fresh service reproducibility, held-out performance and official SOTA remain unverified.

[Runtime](serve_specialist.py) · [Private-archive replay procedure](verify_cold.py) · [Aggregate output](COLD_RESULTS.json) · [Earlier comparison and denominators](TASK_DISPATCH_READOUT.md)

## Completion on the original development roster

Three native open-history requests differed solely in the A/B/C intent string. The two estimators tied on the changed entries and the cold generator breaks ties without the archived task identifier. The verifier rebuilt the entire original request with only the cold tie choices substituted and checked byte-equivalent payloads. The fourth request used a different prepared packet and had an exact successful writer receipt under the same service. We reused it. Three new writer and eight new grading requests succeeded, with 15,181 reported tokens. One Detailed grader returned no usable Match for the fourth task, which was already outside the seven-method intersection. The comparison roster was fixed before this completion.

On the same 145 development tasks (787 positions), the executable dispatcher now has **672 Detailed, 669 Figure 14, and 34/106 paired joint successes**. Archived specialist endpoints gave 672, 671 and 35/106, respectively. Grounding-conditioned QAMC gave 668, 655 and 21/106. The large paired difference over grounding-conditioned QAMC coexists with a one-pair loss to the archived specialist. Pairs reuse tasks; 106 is not an independent sample size. These are mixed historical and fresh first-draw receipts on a repeatedly used development panel, under local Qwen scoring. Three fresh writer requests complete the archive gaps and do not constitute a fresh full-panel replication.

[Completion procedure](complete_cold.py) · [Runner](complete_cold.sh) · [Aggregate](COLD_COMPLETION.json)
