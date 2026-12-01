# Where the shared writer trails the fixed-count specialist

On the [same 144 RPEval development tasks](LEAGUE_RPE.md), the specialist's lead was 56 Detailed and 34 Figure 14 Match positions. Only eight of its nine registered dietary triggers are on the intersection. They account for 2 and 4 positions of the lead. The remaining 136 tasks account for **54 and 30**. All differences below are specialist minus shared B2. The routes were read from the actual deployed writer requests before summing the outcomes.

| Shared B2 writer route | Tasks / positions | Detailed shared → specialist | Figure 14 shared → specialist |
|---|---:|---:|---:|
| Inherited, Influence open, nonempty writer history | 67 / 393 | 272 → 307 | 288 → 313 |
| Executed the registered closure, delivering empty history and uses | 65 / 315 | 276 → 294 | 278 → 286 |
| Inherited, Influence closed, empty history | 4 / 23 | 22 → 23 | 23 → 23 |
| Inherited, no Influence lane, empty history | 6 / 33 | 25 → 26 | 25 → 25 |
| Inherited, no Influence lane, nonempty history | 2 / 12 | 7 → 8 | 7 → 8 |

**The largest gap that can be tested at fixed evidence lies in the final writing instructions.** Of the 67 shared open-history tasks, eight were dietary triggers. Among the other 59, the specialist also used a nonempty B2 packet on 52 tasks spanning 23 source groups. The entire user payload matched the shared writer's payload in every one of these 52 tasks, including source text and order, permissions, task and task plan. On their 311 positions, shared B2 scored 212/226, the archived concise writer scored 220/237 and COMPACT scored 236/239 (Detailed/Figure 14). The fixed-count policy inherited COMPACT on all 52. A direct next test would change only the final writing instructions on unchanged shared B2 packets, with contemporaneous ordinary-writer draws at the same budget. Historical draws do not isolate an expected prompt effect.

On the remaining seven shared-open, non-diet tasks (36 positions), the specialist closed history and led 33 to 24 under Detailed and 33 to 25 under Figure 14. That difference involves admission as well as the writer. Among the shared system's 65 closure tasks, 61 also used the specialist's native closed branch, on which it led by 17 and 12 positions. Empty history can still be paired with different plans and generation instructions.

The [read-only calculation](league_rpe_routes.py) binds inherited writer requests to the deployed request digest and service. One identical request was recovered under another development UID. For each executed closure the registered request must match the deployed digest and contain empty history and permissions. Influence absent, explicitly closed and open are taken directly from the request. A nonempty packet can expose a subset of the original memories. The [numerical breakdown](LEAGUE_RPE_ROUTES.json) includes every observed route-by-diet-by-specialist cell, including the small cells. From the restored checkout, run `python3 -B league_rpe_routes.py` in this directory. No new generation or grading was used.
