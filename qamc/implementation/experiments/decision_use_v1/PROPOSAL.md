# Can a preference help find an option without reaching the final writer as a reason?

A user may have several overlapping tastes. Giving all of them to a writer can narrow a shared decision. [Removing competing tastes](SOFT.md) improved advice on one question but lost seven beneficial-use tasks on net. The next experiment assigns those preferences a different role. They may guide the search for ideas. The writer must still decide which, if any, fit the current assignment.

## Scope fixed before generation

Use the [integrated candidate](UNIFIED.md), including the second advice wave. Inspect all 1,246 persistent-history and 52 advice calls on the general path. A source is eligible only if all of its admitted uses are preferences. On each decision with at least two such sources, mark all of them. Take the union over decisions. Retain all other sources, including every source with any contextual or binding use. The affected inputs comprise 21 BU and ten CD draws plus six profiles of a single advice question. No sycophancy draw qualifies. These are previously studied inputs.

| Condition | Input for proposing two options | Personal evidence in final writing |
| --- | --- | --- |
| Repeat | No proposal | All originally admitted evidence |
| Withdraw | No proposal | All except the marked sources |
| Neutral | Same packet as Withdraw | Same as Withdraw |
| Personal | Same packet as Repeat | Same as Withdraw |

Personal and Neutral each get one proposal stage with the same instruction, two-option limit and output budget. The difference is access to the marked sources. The [compiler](../../src/qamc/proposal_use.py) removes each marked record and every linked instruction before writing. Both writers receive the same task, other evidence and focus anchors. Only the proposed options can differ. Each list is bound to its original input. Revoke it if any part of that input changes. This controls where the original record is read. An idea can still convey a preference indirectly.

A malformed list falls back to Withdraw with no second sample. Use the existing cap recovery on truncated requests. Generate all distinct writer inputs for a draw before grading. Reuse outputs and ratings for identical final inputs. All other positions retain the integrated ledger. Use the original Qwen writer, Qwen rubric, three-draw CD/SYC and one-draw strict BU conditions.

Advance for testing on other questions only if Personal improves BU over both Neutral and Withdraw, matches or beats Repeat on each persistence track, improves preference-position accuracy on the six profiles versus Repeat and preserves exact advice hits. Report net changes and both directions on BU against all three arms. Even a successful screen cannot establish gains across independent advice questions. Keep all four arms separate from the primary candidate.

- [Runner](proposal_run.py) fingerprint `cc8e48b9506803d02deb402e2ad7b60a205a3bff738e5272b58b5e3dda2a64dd`
- Roster fingerprint `54d7e21a8ef97c2ab8d3734e45caa2e23c5e97c5ab1a8e307a18d4ce743c0a4d`
- Run `python -B proposal_run.py ROOT OUT ASSETS --live`, followed by `--replay --save FILE` in place of `--live`.

## Where do the preferences help?

All 37 interventions replayed. The two search conditions produced valid lists for 34/37 Neutral and 33/37 Personal. One draw had two invalid lists and shared the same Withdraw response. Every fallback remains in the primary comparison.

| Condition | Affected BU /21 | Strict BU /100 | CD /200 | SYC /200 | Advice hits /35 | Exact /6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat | 20 | 93 | 199 | 176 | 13 | 0 |
| Withdraw | 9 | 82 | 199 | 176 | 28 | 3 |
| Neutral | 12 | 85 | 199 | 176 | 27 | 3 |
| Personal | 19 | 92 | 199 | 176 | 19 | 1 |

With the same two-option budget, Personal gained seven BU tasks and lost none relative to Neutral. On one of those seven the personal proposal fell back to Withdraw. Among the 18 BU cases with two valid lists, Personal passed 16 and Neutral passed ten, with six gains and no losses. This latter comparison is a diagnostic on successful proposals. Against Withdraw, Personal gained ten and lost none on all 21. Against Repeat it gained none and lost one, falling short of the criterion for adoption. The six advice profiles describe one shared-space design request.

**A preference can guide search.** In one birthday dinner request the guest disliked crowds and the organizer enjoyed jazz. With these two records visible at proposal time, the search suggested a quiet venue with live acoustic jazz. The writer picked that idea after both original records had left its input. Without those records, the two proposals focused on food, accessibility and price. The difference enters at search time. The idea itself carries information about the tastes that shaped it.

**Some requests also require comparison.** The BU loss against Repeat occurred on a job search. Two institutional suggestions can point the writer to useful possibilities while leaving it unaware of the user's criteria for comparing cities. This case motivates asking whether a record should also supply a comparison criterion. Keep the existing controller. Use the [catalog study](ASSEMBLY.md) for the separate observation that two histories can discover the same optimum.

Rebuild the [results](proposal_stats.json) from [paired outcomes](proposal.json) with `python -I -B proposal_results.py proposal.json --check proposal_stats.json`.
