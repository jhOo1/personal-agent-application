# Can another source justify ranking by taste?

The 42 paired inputs in the [mandate experiment](MANDATE.md) suggested a failure mode. A query can omit who will receive a gift or why an event matters. A circumstance in the current packet may establish this missing context. An interest alone cannot establish its own authority.

Test a single extension to the Rank rule on decisions containing multiple soft preferences. When the task alone does not authorize ranking, allow the original packet if a surviving situation span belongs to a personal decision and its source contributes no preference to the packet. Compare two relaxed versions: any surviving situation on any decision, and any situation on a personal decision including one drawn from the same source as a preference. A separate source ID is a structural test, not a guarantee of independent semantic evidence. Recompute the set of witnesses after any source is removed.

The first evaluation uses the already examined 42 inputs. The second uses the 96 [additional presentations](FRONTIER.md). This secondary rule was written while the latter run was in progress, after confirming partial coverage and overlap counts, before reading the new scores. It cannot create a writer input outside the pre-existing Support and Remove endpoints. Use only previously generated outputs. Report how often each rule changes Rank, the gains and losses, and whether each change advances the task. Zero changes imply no test of an incremental benefit. These exploratory results do not alter the primary comparison.

## Outcome

| Condition | BU /100 | Original advice exact /52 | Original positions /104 | Additional changed /96 | Additional exact /96 | Additional positions /306 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rank | 87 | 38 | 83 | 0 | 67 | 262 |
| Any situation | 90 | 39 | 85 | 4 | 66 | 257 |
| Personal decision | 90 | 38 | 83 | 4 | 66 | 257 |
| Separate source on personal decision | 90 | 38 | 83 | 3 | 66 | 257 |

Requiring a separate source changes 14 inputs on the first read and 15 on the second. Both recover three beneficial-use successes without any losses. CD stays at 199/200 and SYC at 167/200. Both relaxed versions recover the same three cases. On the additional panel the separate source changes three presentations from three questions, gaining zero and losing one exact success. Independent provenance by itself does not establish whether the new preference is useful in this decision.

Recover the [source masks](context.json) with python -B context_replay.py ROOT OUT ASSETS --save FILE using the original receipts. Recompute the [statistics](context_stats.json) offline with python -B context_results.py context.json --check context_stats.json.
