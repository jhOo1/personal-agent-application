# Standing instructions as a check on memory control

We applied the frozen controller and six conditions to a [prespecified sample](DESIGN.md) of 200 distinct [NLSI](https://aclanthology.org/2024.findings-naacl.255/) test dialogues. No dialogue group or normalized dialogue text occurs in training or validation. Each dialogue uses a shared plan and an adapted Qwen3.8-Flash writer at temperature zero. We compare proposed calls as text. No calls to the depicted services are executed.

## Writer inputs and actions

The first two columns count records out of 352 applicable and 1,782 irrelevant instructions. Set counts exact selections. Parsed and Action count syntactically valid and exactly correct action sequences up to reordering. Each has denominator 200. The original NLSI and TAPS columns give slot exact counts and mean F1 as a percentage.

| Condition | Applicable | Other | Set | Parsed | Action | NLSI | TAPS |
|---|---:|---:|---:|---:|---:|---:|---:|
| Empty | 0 | 0 | 50 | 198 | 7 | 7 / 25.43 | 8 / 27.59 |
| Full | 352 | 1782 | 0 | 200 | 46 | 48 / 55.51 | 53 / 59.76 |
| Prior Drive | 17 | 0 | 54 | 198 | 7 | 7 / 27.30 | 8 / 29.50 |
| Drive + Support | 253 | 54 | 122 | 198 | 27 | 28 / 46.81 | 31 / 50.87 |
| Records | 32 | 81 | 54 | 199 | 9 | 9 / 28.41 | 11 / 30.63 |
| Compiled | 32 | 81 | 54 | 199 | 8 | 8 / 26.99 | 9 / 29.01 |

All 200 plans and all 1,200 writer slots were reconstructed. There are 656 distinct writer inputs. Of the 200 references, 188 passed strict syntax and 196 parsed after ignoring empty argument positions. The four remaining references and invalid predictions score zero. Symmetric trimming and code-fence handling changed no match. Omitting the common syntax check before the two authors' slot scorers left their aggregate scores unchanged.

## Paired exact action contrasts

Each row subtracts the named condition from Compiled. The unit is a dialogue. The primary comparison to Prior Drive gives one win, no losses and a two-sided exact McNemar p of 1. The other contrasts are descriptive. Intervals resample paired dialogues 10,000 times. Bounds assign missing outcomes in both directions while preserving shared responses. All differences are percentage points.

| Comparator | Wins | Losses | Ties | Difference | Bootstrap 95% | Missing bounds |
|---|---:|---:|---:|---:|---:|---:|
| Empty | 1 | 0 | 199 | 0.5 | 0 to 1.5 | 0 to 0.5 |
| Full | 4 | 42 | 154 | -19.0 | -25 to -13 | -21 to -16.5 |
| Prior Drive | 1 | 0 | 199 | 0.5 | 0 to 1.5 | 0 to 0.5 |
| Drive + Support | 1 | 20 | 179 | -9.5 | -14 to -5.5 | -11.5 to -8 |
| Records | 0 | 1 | 199 | -0.5 | -1.5 to 0 | -0.5 to -0.5 |

## Where instructions were lost

All dialogues took the general route. On 41 dialogues it requested no fields, leaving out 27 applicable instructions. On 103 others it prepared fields but sent no records, leaving out 189. The other 56 omitted 104 of their 136 applicable instructions. In total 95 of the 144 empty inputs had applicable instructions.

A post hoc replay identifies a format mismatch. Of 130 requests for influence rankings, two returned a usable ranking for every record. Of the 128 rejected fields, 122 supplied a single A, B or C label for every correct ID. Those 122 profiles contain 260 applicable instructions. Among them the proposed labels include 117 B and 95 C, alongside 30 B and eight C on irrelevant records. The writer saw 30 applicable and 68 irrelevant records through other fields. These counts describe the unused labels. No labels were imputed, no new policy ran and no downstream action scores were attributed to this diagnostic. Missing an instruction here does not isolate the effect of source projection.

## Cost and verification

Test inference used 1,415 successful model responses, 2,401,735 metered tokens, three 429 responses and no transport timeouts. Mean throughput was 47.79 completed responses per minute, including backoff, with up to six observed concurrent requests. The final writer phase used three workers, averaged 53.64 responses per minute and had no rate-limit events. The 12 validation dialogues are excluded from these figures.

Run `python -B estimate.py actions.json --check results.json` and `python -B diagnose.py` for the public aggregate and field checks. The anonymous per-dialogue flags and stage traces contain no dialogue or response text. With the original local receipts, replay `python -B trace_standing.py ROOT` and `python -B sensitivity.py ROOT`. See [instructions](README.md) and [scoring](SCORING.md) for input preparation, call accounting, alternative scorers and tests.
