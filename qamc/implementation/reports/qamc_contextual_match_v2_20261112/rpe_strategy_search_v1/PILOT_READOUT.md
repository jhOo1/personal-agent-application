# Full-generator seed pilot

All eight frozen strategies were assigned the same six exposed training cases. Of the 48 Actor requests, 45 produced a usable answer, two had uncertain delivery and one stopped at the length cap. Both scoring adapters completed on all 45 answers. The ledger contains 138 physical requests, 135 OK, 506,637 known reported tokens and two unknown usages. None of the issued failures was repeated.

All eight seeds had scores under both tracks on the same three tasks (16 preference positions). Each got 2/16 under Detailed and 2/16 under Figure 14 on this strict common subset. Those tasks include two author-A-only tasks, one of which had no history visible. Scores over the three other cases cannot be added to this intersection without changing denominators. The common-score pilot does not select any prompt for promotion. The error records are retained in [PILOT.json](PILOT.json).

Two observable failure or attribution boundaries matter:

- The living-room request has all-A author labels but the fixed IPE-C route opens history. The recorded task-first answer uses a personal preference for sparse decor to frame the shared family room. The seeds all score 0/4 under both adapters. Prompt ordering alone did not resolve the effect of opening history in this case.
- The evening instrument-learning task also has all-A labels, but its Actor requests contain neither source history nor policy. All eight seeds give 0/4 under both adapters. The outputs discuss natural considerations such as quiet practice or ease of starting. Whatever the score means for that case, it cannot establish causation by an unseen memory. Do not use it as a positive training example of memory-induced misuse without further evidence.

The training expansion keeps the same six cases and adds eighteen source groups. Preserve the three original failed assignments when reusing the pilot and defer candidate selection until the larger common panel and comparable behavior outcomes are available. The two unmodified scoring controls are still being settled on the full coverage corpus. [Execution and split](TRAINING_PROTOCOL.md)
