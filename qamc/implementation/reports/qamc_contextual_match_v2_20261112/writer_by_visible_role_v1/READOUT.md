# Let the visible preference predictions choose a writer

On 58 admitted development tasks, all 348 positions had both Qwen grading templates for three fixed writer contracts. The historical user messages and generation settings matched across all three. The proposed zero-extra-call policy chooses the feasibility writer when a visible source is predicted C, otherwise the constructive writer when one is predicted B, otherwise the general writer. Grades and author roles were joined after the decision. No writer or grader was rerun.

| Writer choice | Detailed | Figure 14 |
|---|---:|---:|
| Always GENERAL | 265 | 277 |
| Always FEASIBLE | 267 | 274 |
| Always CONSTRUCT | 267 | 275 |
| C first | 270 | 278 |
| B first on mixed packets | 268 | 280 |

C first assigned 55 tasks to FEASIBLE and three to GENERAL. It never dispatched CONSTRUCT. The entire improvement over always FEASIBLE therefore came from retaining GENERAL on three packets. B first assigned 48 tasks to CONSTRUCT, seven to FEASIBLE and the same three to GENERAL. The one-source-omitted differences against GENERAL range from +2 to +7 on Detailed and −2 to +5 on Figure 14 for C first. For B first the ranges are 0 to +6 and −3 to +7. The relative order of the two priorities depends on the grading template.

The archived deployed KEEP answer adds a comparator on 55 common tasks and 332 positions. KEEP / GENERAL / C first / B first scored 250/253/263/259 on Detailed and 265/266/268/269 on Figure 14. On 50 tasks containing an author-C position, the same sequences were 234/238/247/243 and 249/250/252/253 out of 310. These count every position in those tasks. All three B-only tasks reached 14/14 on both templates for both policies and KEEP. All-ignore coverage here is limited to two admitted tasks. Tasks on which the deployed system closed history are outside the panel.

Retain this as a low-cost candidate for a distinct exposed source panel. The three retained general drafts matter enough to change the conclusion, and each writer had just one sampled answer per task. These data do not establish stability under fresh generation, improvement on individual C positions, or a reason to replace QAMC-P. [Registered policies](PROTOCOL.md) · [Reproducer](replay.py) · [Counts by track and source omission](RESULTS.json).
