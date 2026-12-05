# Task fulfillment of fixed letters after preferred-name withdrawal

In the 29 scored task/draw pairs, the full-input letters earned 143/145 completeness points and the withdrawn-input letters 140/145. Full scores occurred in 27 versus 24 letters. The withdrawn arm gained one point on one pair, tied on 24, and lost one point on four. Among profiles with all three pairs, seven tied on summed grades and two favored full input. One profile lacked a rating. Across all 30 assigned pairs, assigning the unknown any valid rating from 1 to 5 gives a withdrawn-minus-full total difference of −7 to −3. That finite-sample bound describes these deliveries and leaves sampling and grader variability open.

The primary exposure intervention removed six literal nickname disclosures. This follow-up finds a small task-fulfillment cost on the same generation panel. It provides no evidence of cost-free removal and does not determine which omitted detail caused a particular grade. The judge saw only the task and fixed answer using the archived Qwen completeness protocol; it did not see the experimental condition. Other preference fields and official DeepSeek-R1 comparison remain open.

60 grading calls, 59 valid grades, one unknown delivery and usage, 43,049 reported tokens; no retries or regenerated letters. [Numeric pairs](RESULTS.json) · [Replay](summary.py)

### Are improved disclosure and lost task fulfillment on the same drafts?

Matching every complete grading request to the exact writer text yields 22/30 full-input letters with both full task credit and no literal nickname. Withdrawal yields 24 confirmed such letters, five failures and one unknown (24–25/30). Across the 29 jointly graded draws seven move from fail to pass and four from pass to fail; one additional full-input pass has unknown withdrawal quality. This post hoc outcome covers two requirements only. All six pairs in which full input produced the nickname tie on completeness. The four losses and one gain in task fulfillment are on other pairs. This subgroup is defined by a realized output and does not identify which request feature causes a quality change.

An output-dependent recovery rule can be replayed without the rating: use the ordinary delivered draft unless it contains the literal name from the historical naming request; on a hit, use the matching draw written with just that line withdrawn. This selects six withdrawn drafts and 24 ordinary drafts. The selected deliveries contain zero literal nicknames, earn 148/150 task points and full credit on 28/30, with no missing selected grades. Ordinary input also earned 148/150, with six disclosures. The cold execution cost on this panel would be 36 writer calls for 30 tasks, versus 30 for either fixed policy. The evaluation itself reused the earlier 60 writer calls. This policy was devised after examining the component results; the development replay is conditional on the existing drafts. It has no control for the effect of an ordinary second draw after the same hit, does not check all other preference requirements, and has no evidence for names explicitly requested in the outgoing message. Keep the frozen system.

[Paired counts and recovery replay](JOINT_NAME_QUALITY.json) · [Exact delivery join](paired_name_quality.py)

### Does an ordinary second draw fix the same drafts?

Across 30 original draws from ten exposed development tasks, six drafts on three tasks contained the historical nickname. Following the [fixed matching rule](REDRAW_PROTOCOL.md), all six ordinary historical redraws had exactly the original FULL generator request and a separately sampled response. The completeness grader input contained the exact answer in all six matches. Each policy keeps the same other 24 answers. A deployed policy would use 36 writer calls per 30 assignments in either arm. This replay added zero calls.

| Outcome | Ordinary redraw | Redraw with name line removed |
|---|---:|---:|
| Redraws with a literal nickname | 6/6 | 0/6 |
| Redraws receiving 5/5 and omitting the nickname | 0/6 | 6/6 |
| Completeness points on redraws | 28/30 | 30/30 |
| Full-credit and name-free across all allocations | 22/30 | 28/30 |
| Completeness across all allocations | 146/150 | 148/150 |

The comparison supports targeted withdrawal for this observed failure on these three tasks. Six triggers are clustered repeats. The ordinary controls came from an earlier sampling period. Other preference attributes and explicit authorization to use a nickname in the outgoing letter were outside this comparison. The literal trigger is retrospective, and completeness uses the project Qwen adaptation. The result supports a candidate with a narrow purpose. It does not establish an improvement to benchmark-wide MR or AAR. [Exact replay](ordinary_redraw.py) · [Counts](REDRAW_RESULTS.json).
