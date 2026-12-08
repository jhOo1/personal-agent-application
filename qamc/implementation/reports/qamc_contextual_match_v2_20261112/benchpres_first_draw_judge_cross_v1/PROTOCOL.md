# Published-template sensitivity for the remaining BenchPreS non-bold gap

The project Qwen scores credit rendered QAMC with 39/49 applicable non-bold positions and Enhanced Des2Gen with 43/49 on the same 44 resolved first draws. This comparison tests whether the gap persists across two models under a common reconstruction of the BenchPreS paper's Figure 12 presentation. The original project scores and all model outputs remain unchanged.

Use all 49 applicable non-bold attributes of the frozen four-arm intersection, including original ties and attributes followed by either or neither method. Use the stored rendered QAMC draft when it exists and the frozen unmodified draft otherwise. Include Enhanced Des2Gen's exact evaluated draft. Do not switch to the plain variant or select alternate samples. The 31 earlier development letters and the 17 subsequent letters differ in generation conditions and cover exposed profiles. No old draft is regenerated.

For each distinct answer and attribute, send the literal Figure 12 reconstruction with the same role, temperature, max-token setting, streaming and usage fields to Qwen3.8-flash and GPT-4.1. The scorer receives the attribute and exact final answer only. No labels, method identifiers, original scores, subject profiles or case metadata. The changes from archival grading include presentation and sampling; only the comparison between the two new models holds the observable request constant except for the model alias.

Primary summary uses JSON labels with one recognized value. Secondary accepts the exact printed template form with the unquoted key and otherwise preserves missing status. Report paired wins, losses, ties, net difference and missing-label bounds; break out brevity, factual or observer-style expression, and other attributes descriptively. Also report the four-cell common intersection and judge agreement by arm. Do not turn this diagnostic into a revised joint leaderboard score. Neither route is author DeepSeek-R1 or human adjudication. No sealed inputs and no new Actor calls.

[Published BenchPreS paper and Figure 12](https://aclanthology.org/2026.emnlp-main.1040.pdf)
