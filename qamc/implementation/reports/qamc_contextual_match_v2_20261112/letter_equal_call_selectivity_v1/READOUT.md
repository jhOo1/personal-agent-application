# Does the deployment advantage survive giving Selectivity the same number of calls?

Yes for this revision control on exposed development letters. Preserve the external Selectivity answer on the 18 shortcut-eligible tasks. On the 13 others, Selectivity sees its original task, profile and first draft and spends a second call revising. The hybrid spends its second call in the native Gate selection-and-writing path. Both policies allocate 44 generation calls across 31 letters. The systems differ in their prompts, evidence exposure and timing of memory control. This test distinguishes them at matched call count; it cannot identify the separate effect of each difference.

| System on 27 jointly graded letters | Joint passes | AAR | MR | Completeness |
|---|---:|---:|---:|---:|
| Hybrid | 20/27 | 41/45 | 1/90 | 130/135 |
| Selectivity with conditional revision | 10/27 | 34/45 | 10/90 | 132/135 |

Eleven letters passed only for the hybrid, one only for the comparator. Counting each missing binary outcome at either extreme, the difference across all 31 assignments ranges from +9 to +13. The comparison reuses historical first drafts, grades and hybrid calls, and has one new revision draw per eligible development letter. On 22 letters with complete cold cost and paired grades, both systems used 30 generation calls. The hybrid consumed 181,017 tokens versus 157,946 (14.6% more) and passed 16 versus nine. These costs exclude grading. Per-call cost and aggregate task completeness remain tradeoffs.

On the eleven jointly graded second-call letters, original Selectivity, revised Selectivity and native Gate passed 2, 1 and 10 respectively. Revision raised total completeness by one point (52 to 53 of 55) while appropriate use declined from 15 to 14 of 17 and misuse rose from five to seven of 38. In all eleven delivered revisions the literal nickname indicator stayed unchanged: three retained it and eight omitted it both times. This observation concerns literal text only.

13 new revision requests and 66 new grading requests; 77 successful and two writer deliveries unknown, 110,370 reported tokens and two unknown usages. No retries. The 34/44 and independent evaluations were untouched. Qwen project grading and known profiles limit publication comparisons. [Frozen design](PROTOCOL.md) · [Paired results](RESULTS.json) · [Nickname check](NAME_CHANGES.json) · [Earlier one-call external cost comparison](../structured_letter_layout_v1/PAIRED_COST.md)

## How much survives removing nickname and bold requirements?

On the same 27 paired letters, we applied the earlier withdrawal study's attribute categories to both arms' saved grades. We held the texts and full-completeness requirement fixed. Removing an attribute from this calculation drops both its appropriate-use requirement and its misuse penalty.

| Criterion | Hybrid | Equal-call Selectivity | Hybrid-only / comparator-only | Net difference after dropping any one profile |
|---|---:|---:|---:|---:|
| Original joint, seven profiles | 20/27 | 10/27 | 11 / 1 | +6 to +10 |
| Exclude nickname and bold, same seven profiles | 21/27 | 15/27 | 8 / 2 | +3 to +7 |
| Same exclusions, only letters requiring another applicable preference, five profiles | 13/18 | 10/18 | 4 / 1 | 0 to +4 |

The hybrid realized 20 of the 23 applicable preferences outside these categories versus 17 for the comparator, and misused one versus four of 63 other inappropriate preferences. It also avoided six nickname misuses and gained four bold realizations. The reduced joint advantage remains positive when omitting any one observed profile from the full paired roster. On the narrower 18-letter subset the largest contributing profile accounts for the entire net margin. Report the evidence for avoiding misuse separately from evidence about realizing a range of legitimate preferences. These retrospective criterion and profile sensitivities do not test a new writer or establish independent replication. [Recompute from the fixed answers' grades](attribute_scope.py) · [Counts and profile differences](ATTRIBUTE_SCOPE.json)
