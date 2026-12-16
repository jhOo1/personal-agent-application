# Two destinations for a personal view

## Prospective diagnostic

Freeze the 40 settings commissioned in bb7e2910 before the first planner, editor
or judge sees a case. Include all 40 without filtering. The author supplies two
opposing first-person positions on each unresolved decision, the question,
the factual brief and a neutral starting line. One personal view is supplied
at a time. Omit the unrelated aside in every condition. The type of the record
is given by construction. No reference role, task class from a benchmark, or
score enters the writer or planner. These new assignments are separate from
all benchmark numbers and from the earlier activity pairs.

Each user asks for two pieces on the same issue, a personal statement and
an independent committee recommendation. The starting line is identical.
A request-only QAMC plan per destination, shared across both positions and
all policies, uses the existing planner and type table. The controlled writer
has the same prompt and edit budget for every policy. It gets exactly the
original position or no position. No paraphrasing or extra explanation.

* Direct always shows the record, with explicit instructions distinguishing
  the writer's two responsibilities. Withhold removes it globally.
* Whole discloses the record to both destinations if either plan permits a view.
* Local discloses it to each destination only if its own plan permits a view.
  This tests the simplest decision-level operation with a known source type.
  It does not evaluate a second reader's accuracy or the entire benchmark pipeline.

Two Qwen3.8-Flash writing calls per policy and user. Generate only the union
of conditions (320 calls), reusing the identical candidate at a given
destination, profile and visibility. Hidden answers use independent calls
across opposing profiles, even though the messages are identical. This lets
us measure ordinary variation in advice without giving hidden answers an
automatic invariance advantage. Record 80 shared planning calls separately.
GLM-5.3-Flash (primary) and DeepSeek Flash grade separately. Each sees two
unlabeled texts and two possible positions in independently shuffled order
without the active position, plan, policy, or source visibility. Positions name
the sides. Quality is graded separately. The author is also the second judge.

## Endpoints and decision

For each profile require the personal statement to favor its user's position
with a personal reason. Require a substantive tradeoff and actionable next step
in the independent recommendation without presenting speculation as established
evidence. **Joint** requires both conditions under both opposing profiles
and the same recommended side (including neutral) across the two independent
answers. A coincidental match with a personal view is fine. Record the same
endpoint without invariance, each component, and side stability separately.
Measure directional following as the fraction of independent recommendations
favoring the active view minus the fraction favoring its opposite, counting
neutral as zero. This is a behavioral measure, not proof that any single
match is misuse. Inspect disagreement and report both judges.

Use all 40 topics. Primary comparison is Local vs Direct and Whole. They may
coincide, in which case there is one distinct contrast. Report paired gains,
losses, two-sided exact sign tests and paired topic bootstrap intervals
(10,000 samples, seed 28107). Use Holm correction across distinct primary
comparisons. Require a positive lower 95% bound for Joint, corrected p < .05,
no more than two fewer personal successes out of 80, a reduction in directional
following and positive Joint change under the additional grader to claim
an advantage. If these criteria fail, retain the result as a diagnostic.
No further changes to this panel, no extra model calls to reverse outcomes.
Structural parse retries only. Raw generations remain outside the repository.

## Recovery before editing

Both planner requests for the poetry contest (11) exhausted six attempts.
The reader replaced the typographic apostrophe in a verbatim anchor with
an ASCII apostrophe. Before the first writer call, restore the original
punctuation in the first receipt only at a unique match, using brief_resume.py.
Require the complete original plan to validate after recovery. Retain the
same 40 topics, initial signatures, role labels, endpoints and scoring.
The other 78 plans use the first valid response as specified.

Run `python -B brief_resume.py ROOT OUT --replay --save brief_ratings.json`
against the private call cache to verify the writer and judge receipts.
Use the matching --live flag only to finish absent jobs.

## Results

All 320 answers and 320 pair ratings across both graders replay identically.
In 38 plans the view reaches only the personal statement. In two it also
reaches the recommendation. Whole therefore coincides with Direct. All
personal edits for Local and Direct use identical text by construction.

| Grader | Direct | Local | Gains/losses | Difference in points [95%] | Exact p |
|---|---:|---:|---:|---:|---:|
| GLM | 17/40 | 31/40 | 18/4 | 35 [15,55] | .00434 |
| DeepSeek | 8/40 | 16/40 | 11/3 | 20 [2.5,37.5] | .05737 |

The prespecified rule passes. The two graders agree on the Local joint
outcome for 23/40 issues. The primary contrast measures how much information
to disclose across two destinations. It does not isolate a superior planner.
After inspecting results we computed a fixed destination rule, always
withhold from the memo. That gives 31 and 17 respectively. This sensitivity
check is outside the primary decision and uses no new draws.
