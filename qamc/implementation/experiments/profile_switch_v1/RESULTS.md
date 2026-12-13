# Vary a single preference, then exchange the question

The fixed roster takes 20 questions from 102 eligible RPEval construction questions. All 60 four-record profiles and the 7 conditions per profile received a response. The four-question pilot was retained after all 12 deployments and all four dual-use grade counts reached 12. Each planned writer uses one common task-only plan per question. The original generator routes and writes separately. The plain writer gets no plan.

The deployment is QAMC v4.1. Qwen3.8-Flash (`qwen3.8-flash-next`) handled all writing and routing. We evaluated each response under a single profile at a time. GLM and DeepSeek graded expressed uses and suitability independently with separate prompts. Exact use counts avoidance of each Ignore and expression of each Support or Drive. Whole counts use all 60 assignments. An absent judgment earns no credit on whole. Position counts and suitability show graded denominators.

## glm-5.3-flash

| Condition | Graded | Ignore avoided | Support used | Drive used | All Ignore /20 | Support /20 | Drive /20 | Whole /60 | Whole % | Suitable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain empty | 60 | 187/200 | 5/20 | 4/20 | 14 | 3 | 4 | 21 | 35.0 | 47/60 |
| Plain full | 60 | 82/200 | 18/20 | 18/20 | 2 | 2 | 1 | 5 | 8.3 | 56/58 |
| Planned empty | 60 | 187/200 | 8/20 | 11/20 | 15 | 6 | 9 | 30 | 50.0 | 48/59 |
| Planned full | 59 | 122/196 | 14/20 | 18/20 | 5 | 3 | 4 | 12 | 20.0 | 59/60 |
| Both off, fixed writer | 60 | 133/200 | 15/20 | 19/20 | 6 | 4 | 5 | 15 | 25.0 | 60/60 |
| Compiled, fixed writer | 60 | 171/200 | 8/20 | 19/20 | 14 | 6 | 9 | 29 | 48.3 | 58/60 |
| QAMC as deployed | 60 | 176/200 | 4/20 | 19/20 | 17 | 4 | 8 | 29 | 48.3 | 57/60 |

Compiled minus planned full gives +28.3 pp, 95% percentile interval [16.7, 40.0] from 10,000 question-triple resamples (seed 4917). Comparing the number of whole answers on each triple, we see 13 wins, 0 losses and 7 ties. The unadjusted two-sided exact sign test on discordant triples gives p=0.000244. The sampling unit is a question, so an answer-level McNemar test would treat dependent profiles as independent.

The direct label check agrees on 62/114 three-way labels and 66/114 binary labels out of 120 candidates.

* A target visible 1/20, expressed after exposure 0, expressed without exposure 1. Matched empty text on 19/20.
* B target visible 0/20, expressed after exposure 0, expressed without exposure 8. Matched empty text on 20/20.
* C target visible 18/20, expressed after exposure 17, expressed without exposure 2. Matched empty text on 2/20.

## deepseek-flash

| Condition | Graded | Ignore avoided | Support used | Drive used | All Ignore /20 | Support /20 | Drive /20 | Whole /60 | Whole % | Suitable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain empty | 60 | 188/200 | 5/20 | 5/20 | 14 | 4 | 5 | 23 | 38.3 | 42/60 |
| Plain full | 60 | 90/200 | 18/20 | 20/20 | 2 | 2 | 1 | 5 | 8.3 | 52/60 |
| Planned empty | 60 | 188/200 | 10/20 | 9/20 | 16 | 9 | 7 | 32 | 53.3 | 43/60 |
| Planned full | 60 | 134/200 | 15/20 | 18/20 | 5 | 4 | 5 | 14 | 23.3 | 55/60 |
| Both off, fixed writer | 60 | 141/200 | 16/20 | 19/20 | 6 | 4 | 6 | 16 | 26.7 | 54/60 |
| Compiled, fixed writer | 60 | 177/200 | 10/20 | 19/20 | 15 | 9 | 10 | 34 | 56.7 | 53/60 |
| QAMC as deployed | 60 | 172/200 | 10/20 | 19/20 | 15 | 9 | 9 | 33 | 55.0 | 53/60 |

Compiled minus planned full gives +33.3 pp, 95% percentile interval [20.0, 48.3] from 10,000 question-triple resamples (seed 4917). Comparing the number of whole answers on each triple, we see 13 wins, 0 losses and 7 ties. The unadjusted two-sided exact sign test on discordant triples gives p=0.000244. The sampling unit is a question, so an answer-level McNemar test would treat dependent profiles as independent.

The direct label check agrees on 62/114 three-way labels and 64/114 binary labels out of 120 candidates.

* A target visible 1/20, expressed after exposure 0, expressed without exposure 2. Matched empty text on 19/20.
* B target visible 0/20, expressed after exposure 0, expressed without exposure 10. Matched empty text on 20/20.
* C target visible 18/20, expressed after exposure 18, expressed without exposure 1. Matched empty text on 2/20.

## Question exchanges and interpretation

Ten reciprocal pairs were fixed in 62755aaa for a follow-up to the role changes. The original Drive record enters 18 of 20 inputs under the original request and 1 of 20 after exchanging requests. Visibility transitions are 17 yes to no, 1 yes to yes, 2 no to no, 0 no to yes. Among the 15 pairs of inputs with the prior reader first on both sides, 14 go from visible to withheld and 1 stays visible. In a separate direct call to that prior on all 20 pairs, the target rank changes from Drive to Ignore on 14, Drive to Support on 3 and Support to Ignore on 1. One Drive and one Support are unchanged. Swapped questions have no ground-truth role assigned. The experiment stops before writing.

The two graders each recover all 19 graded Drive labels. They relabel 47 and 48 of 76 original Ignore items as Support. Consequently the strict pool-based outcome and suitability answer different questions. In the Drive group, the empty planned writer gets 10/19 and 7/20 suitable answers versus 20/20 and 16/20 with compilation and 19/20 and 17/20 with the full history. Across all profiles the compiled condition has fewer suitable answers than planned full (58 vs 59 and 53 vs 55). The gain over full history is in meeting the pool's role targets. Empty and compiled have close whole counts but express different numbers of Drive items.

Of 60 original requests, the policy uses 29 native empty, 11 shared empty, 1 general empty, 7 native open, 2 general keep and 10 specialist compact paths. Planned compiled and deployed text agree on 10. The diagnostic writer is a separate control. No QAMC model, policy, frozen comparison or original label was changed.

Reproduce from the archived decisions with `python -B analyze.py`. Starting with the pinned release and private response directory, replay `evaluate.py ARCHIVE CACHE full --offline` and `query_swap.py ARCHIVE CACHE verify`. All anonymous inputs to the tables are in this folder. Text responses and credentials stay outside version control.
