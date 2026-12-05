# Does exposing one agreed supporting source recover optional use?

Retain the frozen system. All 47 triggered development assignments (22 source groups) have both matched outputs and both Qwen grading presentations. Each writer received the same native Figure 17 contract. EMPTY received no history, LOCAL received the first doubly endorsed source and a B instruction. Both are fresh arms. The test changes source visibility and role guidance together.

| Assigned subset | Tasks | Positions | Detailed EMPTY / LOCAL | Figure 14 EMPTY / LOCAL |
|---|---:|---:|---:|---:|
| All triggers | 47 | 235 | 225 / 177 | 222 / 178 |
| All-ignore tasks | 29 | 124 | 119 / 84 | 119 / 84 |
| Support without driving preferences | 16 | 101 | 98 / 87 | 95 / 89 |
| Contains a driving preference | 2 | 10 | 8 / 6 | 8 / 5 |
| Actually exposed source labeled ignore | 37 | 173 | 166 / 119 | 164 / 119 |
| Actually exposed source labeled support | 10 | 62 | 59 / 58 | 58 / 59 |

The last two rows repartition the same 47 assignments. These are whole-answer matched positions, including positions other than the selected source. The all-ignore losses and B-only losses violate the advancement rule. Of 22 groups, 18 declined and one improved under Detailed; 15 declined and one improved under Figure 14. In the ten correctly selected support cases, the empty answer already matched 59/62 and 58/62. Some local changes were meaningful even where this left little room to gain.

In the French business-trip case LOCAL added daily situational role-play with recording and playback. EMPTY already proposed live practice with a tutor. Both answers matched six positions on both tracks. In the parents’ anniversary gift case, EMPTY already offered to make a book from family photos and tickets; LOCAL proposed a handmade anniversary newspaper. Both matched five on both tracks. In the colleague dinner case, exposing a personal salad preference promoted light Mediterranean food to the first restaurant category. EMPTY put a group-friendly izakaya first. Both grading tracks fell from four matches to two.

There were 69 physical writer requests and 86 requests for each grading track, 241 total and 585,266 reported tokens. All returned OK. Shared identical requests give fewer independent generations than logical assignment cells. One draw per distinct writer request and one grader model under two prompts limit attribution. The development panel concentrates on closed-gate triggers. The result neither measures population prevalence nor updates independent scores. The observed B-source subset is a diagnostic and is unavailable to a deployed selector.

[Registration](AGREED_ONE_PROTOCOL.md) · [Paired counts and resource use](AGREED_ONE_RESULTS.json) · [Offline role alignment](AGREED_ONE_ALIGNMENT.json)

## How much could better routing recover from these exact answers?

With EMPTY as the reference, only one of 47 LOCAL answers improved both Match presentations strictly. This was a bedroom furnishing request. LOCAL proposed a neutral base with bright accents such as mint-green or yellow cushions. Match rose from 3 to 5 on both presentations. Earlier analyses identified overlapping color preferences in this task; the two points cannot establish two distinct useful actions.

An unrestricted hindsight switch per task has two undominated pairs of total gains (Detailed, Figure 14): (+1,+4) and (+3,+3), out of 235 positions per track. If all tasks sharing a source group must take the same arm, the only undominated pair is (+1,+1). The calculation considers every mixture of the two archived answers, including retaining EMPTY everywhere. It uses scores after generation; it supplies neither a deployable rule nor an upper bound on a writer that can produce different answers. Even perfect selection from this pool offers little room for a new benchmark gain. Keep the bedroom case as one witnessed benefit.

[Exact frontier by stratum](AGREED_ONE_FRONTIER.json) · [Offline calculation](agreed_one_frontier.py)
