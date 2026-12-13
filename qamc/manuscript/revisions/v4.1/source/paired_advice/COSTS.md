# Generation costs from saved receipts

Run `python -B cost_replay.py` with `costs.json` in the same directory. The public report uses only the standard library. Counts cover successful model calls from input to answer, including planning, reading, routing and packet preparation where used. They exclude evaluation. A token is one unit reported by the provider. Cached input is part of prompt usage and reasoning is part of completion usage. Neither is added twice or subtracted. Failed attempts without usage have unknown cost. These data establish resource usage, not a monetary charge.

## Fixed writer and task plan, 24 questions and 48 profiles

Each cell gives successful calls / total tokens. The first column estimates separate execution per profile by counting each reference to the observed response. The second shares only the plan across the two profiles. The last reuses every identical request within a policy and question. All three are alternative allocations of the same recorded usage. Fresh outputs and provider cache hits could differ.

| Policy | Separate profiles | One plan per question | All identical requests shared |
| --- | ---: | ---: | ---: |
| Empty | 96 / 108154 | 72 / 93080 | 48 / 54077 |
| Full | 96 / 127388 | 72 / 112314 | 72 / 112314 |
| Prior Drive | 143 / 199596 | 119 / 184522 | 119 / 184522 |
| Records | 258 / 425402 | 234 / 410328 | 232 / 407553 |
| Compiled | 258 / 427629 | 234 / 412555 | 232 / 409780 |

Compiled includes 48 task plans, 39 IPE reads, 33 MLE reads, 45 routes, 45 packet preparations and 48 writers under separate execution. The admission path can skip stages. Its 28 plan requests matched the fixed plans exactly and count only once per profile. Records reuses the same admission path. Prior Drive runs IPE on all 48 profiles. One unparseable result consumed the plan and reader but had no writer. Restricting all methods to 47 complete profiles gives 124901, 196755 and 421570 tokens for Full, Prior Drive and Compiled respectively.

## Observed calls with shared receipts

The original five-policy union used 24 plans, 171 upstream calls and 156 writers. The union shares responses across policies as well as profiles. It includes a single extra Full writer attempt with status 503 and no metered tokens. Stage totals and token multisets match the independent timing ledger. Never add the rows below to obtain expenditure.

| Pool | Plans | Other upstream | Writers | Prompt + completion | Total tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full + Empty | 24 | 0 | 72 | 70278 + 81039 | 151317 |
| E3 | 24 | 0 | 72 | 62244 + 69241 | 131485 |
| Compiled + Empty | 24 | 162 | 66 | 167588 + 275396 | 442984 |
| Mixed | 24 | 171 | 156 | 254246 + 378180 | 632426 |
| Empty matched to Mixed writers | 24 | 0 | 156 | 130339 + 138182 | 268521 |

All pools share the first 24 plans and 24 Empty answers (54077 tokens). Full + Empty uses both Full answers per question. E3 uses the first two additional Empty draws per question in the prespecified order (77408 tokens). These pools match on 96 successful calls, with 15.1% more tokens for Full + Empty. They differ in attempted calls owing to the 503. The Empty follow-up uses 132 independent draws (214444 tokens) beyond the shared original. The separate Full and Compiled repetitions use 48 additional writers each (95935 and 92948 tokens). All repeated slots use separate receipts for identical inputs. They incur no new upstream work. Across the original union and both follow-ups there were 579 successful generation calls and 1035753 reported tokens.

## Native execution and the earlier study

In the 24-question study the collector intercepted the native writer and used a controlled writer. Only 21 of 48 native writer inputs matched the controlled Compiled requests. A complete native execution total is unavailable.

The earlier 20-question study retained native writer receipts. Its 80 profiles include the original 60. Separate execution yields 160 / 200343 for Full, 240 / 310843 for Prior Drive and 332 / 491434 for Compiled under a common plan. Native QAMC uses its own routing and writing, including just 26 plan references, for 278 / 410441. Sharing all identical native requests gives 244 / 388065 plus one unmetered failure. The union of the five selected conditions contains 386 successful receipts and 637626 tokens. This excludes other interventions and grading in the archive. The native answers for the first 60 match the published answer digests. The other 20 are recovered from terminal receipts.

## Independent checks

`estimate(data, 'paired', 'compiled', mode='profile', stage='PacketPreparation')` returns the proposal cost. Pass `stage=None` for all stages. `budgets(data)` returns the pool totals. Load `data` with `json.load` from `costs.json`.

Each ledger row groups receipts by stage and two reference-count vectors in the listed policy order, followed by the summed fields. Each digit counts uses of each receipt by that policy. The first vector covers the whole study. The second selects the 47 complete profiles, the earlier 60 profiles, or the first two extra Empty draws per question. Multiplying by reference counts estimates independent use. Counting each group once when any selected policy uses it gives the request union. Failed receipt counts remain unique.

With the frozen policy dependencies, a populated offline tokenizer cache and the original local receipts, run

```
python -B cost_replay.py --receipts ARCHIVE ORIGINAL REPEAT EMPTY PROFILE_ZIP
```

Supply the source dataset zip, three collection directories and the earlier receipt archive in that order. The replay blocks network access and writes, reconstructs transport keys after model substitution and removal of streaming options, and checks both attempts up to the first answer. It validates request aliases and deliveries against the published ledgers, then checks the anonymous aggregates. `--emit` prints only those aggregates.
