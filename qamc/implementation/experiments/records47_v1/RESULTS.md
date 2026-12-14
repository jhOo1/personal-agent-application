# With and without instructions

We completed the registered eight missing inputs in 32f33e57 with eight Qwen generations and 16 grades. All 24 service requests returned. One GLM response gave 7.5 of eight preference hits. Only integer credit is valid. The frozen parser leaves this profile unscored. No retry was made.

We fix the plan, selected records and writer. For the 26 questions with identical writer requests both variants use the same draft. The other 21 requests differ only in the uses field. Counts below use the same questions on both sides for each grader.

| Grader | Profiles | Slots | Records correct slots | Compiled correct slots | Records exact | Compiled exact | Compiled wins / losses / ties | Exact paired p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen | 47 | 283 | 252 | 247 | 27 | 27 | 0 / 0 / 47 | 1 |
| GLM | 46 | 275 | 248 | 244 | 30 | 29 | 0 / 1 / 45 | 1 |

Among changed writer inputs, Qwen gives 13 of 21 exact hits either way. GLM gives Records 13 of 20 and Compiled 12 of 20. On all 47, Compiled minus Records is 0 under Qwen and between −2 and −1 profiles under GLM. The denominators for the latter bounds include the unresolved profile. The low number of disagreements limits claims of equivalence.

Prior Drive changes which records enter the prompt. It receives 34 and 41 exact hits on all 47. These results separate selection from instructions. The fixed writer sees 283 possible preferences across 47 published questions, with no new data split or change to the main system comparison.

## Reproduction

From this directory, run `python -B summarize.py` with the bundled grades. Each row gives the source index, number of preferences, flag for the same writer input and the Qwen and GLM evaluations in that order. Each evaluation lists Compiled, Prior Drive and Records. Each pair is a correct-slot count and whole-profile hit. Null denotes an unavailable grade.

The offline check `python -B collect_records.py PRIVATE --offline` replays the original registry and private calls. Without a mode it only checks the pending roster. Only `--live` can dispatch, under an exclusive queue reservation. Existing responses are immutable. The request distribution across keys was 8, 8, 8. Measured peak concurrency was 10, with 23 replies in the busiest 60 seconds. Median latency was 7.28 seconds, p95 45.45 seconds. There were no 429 responses or timeouts.
