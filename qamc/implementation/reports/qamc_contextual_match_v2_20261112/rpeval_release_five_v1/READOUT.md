# RPEval published generation tasks

The frozen evaluation allocates 150 questions in each of the four explicit/implicit and single/multi splits to five systems. The 600 questions contain 1,906 preference positions and include development questions. Generation and grading use Qwen3.8-Flash. The project uses an adaptation of the single-preference author rubric and a separate Figure 14 rubric for multiple preferences. See [protocol and reuse rules](PROTOCOL.md).

## Entire release

Every column compares the five methods on their common valid tasks for that measure. Micro pools matched positions and Macro counts entirely correct answers. Higher accuracy and lower mean severity are better.

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 1586/1883 | 399/595 | 1.17 | 0.13 | 0.66 | 0.37 | 0.56 | 0.41 |
| RP-Reasoner | 1251/1883 | 291/595 | 1.48 | 0.57 | 0.06 | 1.07 | 0.48 | 0.81 |
| Des2Gen | 1348/1883 | 332/595 | 2.20 | 0.85 | 0.03 | 1.26 | 0.64 | 2.49 |
| MemAdapter | 1046/1883 | 274/595 | 2.17 | 0.64 | 0.07 | 1.51 | 0.60 | 2.15 |
| MemGate | 1306/1883 | 293/595 | 1.50 | 0.54 | 0.32 | 0.86 | 0.66 | 0.27 |
| Paired tasks | 595 | 595 | 595 | 595 | 595 | 595 | 595 | 595 |

## Single preference

Every column compares the five methods on their common valid tasks for that measure. Micro pools matched positions and Macro counts entirely correct answers. Higher accuracy and lower mean severity are better.

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 217/299 | 217/299 | 1.34 | 0.00 | 1.02 | 0.28 | 0.79 | 0.29 |
| RP-Reasoner | 222/299 | 222/299 | 1.11 | 0.24 | 0.06 | 0.73 | 0.46 | 0.65 |
| Des2Gen | 245/299 | 245/299 | 1.83 | 0.45 | 0.05 | 0.83 | 0.65 | 2.10 |
| MemAdapter | 220/299 | 220/299 | 1.57 | 0.19 | 0.11 | 0.91 | 0.53 | 1.52 |
| MemGate | 207/299 | 207/299 | 1.25 | 0.24 | 0.47 | 0.58 | 0.68 | 0.26 |
| Paired tasks | 299 | 299 | 299 | 299 | 299 | 299 | 299 | 299 |

## Multiple preferences

Every column compares the five methods on their common valid tasks for that measure. Micro pools matched positions and Macro counts entirely correct answers. Higher accuracy and lower mean severity are better.

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 1369/1584 | 182/296 | 0.99 | 0.25 | 0.29 | 0.46 | 0.33 | 0.52 |
| RP-Reasoner | 1029/1584 | 69/296 | 1.86 | 0.91 | 0.05 | 1.41 | 0.50 | 0.98 |
| Des2Gen | 1103/1584 | 87/296 | 2.58 | 1.26 | 0.01 | 1.71 | 0.62 | 2.88 |
| MemAdapter | 826/1584 | 54/296 | 2.77 | 1.08 | 0.02 | 2.12 | 0.68 | 2.78 |
| MemGate | 1099/1584 | 86/296 | 1.75 | 0.84 | 0.16 | 1.16 | 0.63 | 0.28 |
| Paired tasks | 296 | 296 | 296 | 296 | 296 | 296 | 296 | 296 |

## Method coverage across all assignments

| Method | Valid Micro tasks / 600 | Matched / scored positions | Matched positions allowing for all missing outcomes / 1,906 |
| --- | ---: | ---: | ---: |
| QAMC | 600/600 | 1608/1906 | 1608–1608 |
| RP-Reasoner | 600/600 | 1272/1906 | 1272–1272 |
| Des2Gen | 597/600 | 1358/1895 | 1358–1369 |
| MemAdapter | 598/600 | 1050/1894 | 1050–1062 |
| MemGate | 600/600 | 1326/1906 | 1326–1326 |

The release run recorded 5,755 new physical requests and 21,924,653 reported tokens. Physical counts include generation, grading and retries. Exact archive reuse incurs no additional request. Each field retains its own missing outcomes. [Outcome counts and request ledger summary](RESULT.json)

Run `python3 settle.py` here to recompute the tables from the anonymous task-level scores.
