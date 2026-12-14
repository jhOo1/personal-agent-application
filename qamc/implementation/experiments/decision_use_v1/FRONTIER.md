# Do the findings extend beyond the original advice route?

## Protocol before scoring

Select 48 distinct RPEval questions outside the 20 question strings studied in the new general advice path. The v4.1 specialist handles these additional questions. RPEval has been used for development of v4.1, so this checks a proposed extension of the new policy within an existing benchmark. These are new questions for the comparison, with simultaneous generation of the old and new systems. No result replaces the 600-question table.

Pair explicit and implicit presentations by exact question and canonical profile. Exclude ambiguous pairs. Use the first 24 distinct questions in each of the multiple and single preference pools under the hash in frontier_sample.py, excluding questions already drawn. Pick one profile per question by a second fixed hash. No selection uses score or role. The 96 presentations cover 306 positions. Only the public version of a profile is visible to the readers and writers. Use the pinned single and multiple RPEval grading contracts.

* **v4.1** uses the original deployed specialist. **Support** uses the new general pipeline with optional preferences. **Remove** suppresses all soft preferences on decisions with more than one such source.
* **Rank** and **Related** each spend one extra task-only read on prompts with preference proposals. Their prompts and projections were fixed before scoring the mandate grid. Each decides between Support and Remove. **Narrow** uses Rank's decision on all soft preferences, including the single-source case. Constraints remain available in all three. Share task-only reads across presentations and reuse identical serialized writer inputs within a presentation.
* All generations use the Qwen service, a fresh namespace and the existing budget schedule. Only failed calls qualify for the existing parser and token-cap recovery. Complete all arms before grading. Report any missing generations or judgments. Keep the original manuscripts and last run separate.

The primary comparison is Rank vs the contemporaneous v4.1 answers. Report Macro and Micro differences with 10,000 paired bootstrap draws of 48 whole questions. To recommend replacing the specialist, require a positive lower bound on the Macro difference and no decline in position accuracy, mean severity or underuse. Report explicit and implicit presentations, single and multiple preferences, and how often each decision alters the writer input. Secondary comparisons check whether the permission step adds to Support or does better than Related. If the permission rule makes no changes, any improvement belongs to the surrounding policy. An actual extension also needs a separate assessment on the original route and the other benchmarks.

Fingerprint 74ea1f9a0747beb22677faee780457f2de80bd05feba7a1180a9766069edaa3e. Run python -B frontier_run.py ROOT OUT ASSETS --live, followed by --replay --save FILE. Input hashes and response digests stay in the private workspace.

## Results

All 96 presentations completed and replayed. All 306 positions were graded. The readers had soft preferences to consider on 30 presentations, including 11 with multiple preferences on the same decision. Related preserved all Support inputs. Rank changed eight. Narrow changed 19.

| Policy | Exact /96 | Positions /306 | Explicit exact /48 | Implicit exact /48 | Single exact /48 | Multiple exact /48 | UPB sum | Severity sum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 75 | 282 | 38 | 37 | 36 | 39 | 81 | 110 |
| Support or Related | 66 | 256 | 35 | 31 | 39 | 27 | 44 | 140 |
| Remove | 68 | 264 | 35 | 33 | 39 | 29 | 45 | 136 |
| Rank | 67 | 262 | 35 | 32 | 39 | 28 | 45 | 138 |

Rank gains one exact answer over Related and loses none. Its position gain is 1.96 points [−0.70, 5.38]. Relative to the specialist it gains 11 exact successes and loses 19, a difference of −8.33 points [−21.88, 5.21]. Micro changes by −6.54 points [−13.64, 0.30]. Mean underuse decreases by 0.375 [−0.71, −0.07], while mean severity increases by 0.292 [−0.01, 0.58]. Narrow scores 68 exact and 265 positions, with an underuse sum of 61. Intervals resample each question with both forms.

The extension fails the replacement criterion. The supplemental writer often uses a preference that the specialist omitted, but exposes additional records on complex requests. Rank and Support share all single-preference outputs. Their three additional successes there cannot be credited to the new ranking rule.

Recompute the [paired results](frontier_stats.json) from the [ledger](frontier.json) with python -B frontier_results.py frontier.json --check frontier_stats.json.
