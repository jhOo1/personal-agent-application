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
