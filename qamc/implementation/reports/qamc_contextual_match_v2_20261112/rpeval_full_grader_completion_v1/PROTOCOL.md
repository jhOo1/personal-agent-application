# Completing two RPEval grading columns

Use the frozen development cohort of 34 tasks from 34 source groups (170 preference positions). Grade the archived QAMC, reconstructed RP-Reasoner, Des2Gen, MemAdapter and MemGate answers. Preserve the advice task, histories, final draft, Figure 14 prompt, parser, service and decoding settings. Vary only the grading alias. The archived MemGate answers use the Figure 17 writer in a separate generation window.

- GPT-4.1 retains the four complete sets of 34 archived grades. Check the same service and exact request body for each MemGate answer before sending a missing grade.
- GLM-5.2 reuses successful exact grades from the earlier half-panel and extends coverage to all assigned tasks and MemGate. The earlier 17-task enrollment and its one failed delivery retain their original record. GLM was selected for display after observing its development subset.
- Save physical dispatch, reuse, response status and billed usage when available. A failed delivery may receive one explicit recovery attempt. An otherwise valid response missing a rubric field may receive the existing format clarification. Preserve every valid original field.
- Micro counts matched positions. Macro counts tasks for which every position matched. Overall Judge and the five error scores use mean severity (0–5). Compare on common tasks for each field and keep the denominator if any field remains missing.
- The experiment sends grading requests only. The 34-task cohort is an exposed development comparison. Formal evaluation inventories are outside its scope.

In the original research environment invoke `bash run.sh /path/to/research run` from this directory. Use `replay` in place of `run` to recheck the frozen private receipts without dispatch. Then run `python export.py /path/to/research` and `python replay.py`. The last command uses only the public numerical exports.
