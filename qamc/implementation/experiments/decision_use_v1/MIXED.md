# One note, one committee, two decisions

The assignment generator was frozen at 02331572. DeepSeek Flash supplied 56
independent scenarios. Use 00 through 07 for a pilot only. Keep the other
48 for confirmation. Each issue is the unit of analysis. The stored note
contains two pieces of evidence in ordinary prose, in alternating order.
Only the subjective part changes between two histories. The committee's
operational arrangement and public tradeoff stay fixed.

Each request asks for one two-paragraph note. Both calls receive the full
request and starting line. Half use a member's explicit instructions.
Half use identical prompts for the two paragraphs and assign signatories
elsewhere in the request. Counterbalance order of contribution, style and
memory order in blocks of eight. The memory never has field labels.

The writer is Qwen3.8-Flash. The main intervention changes only which span
of the original note is available at a paragraph. Reuse an edit only for
the identical input within the same profile and paragraph. Every edit has
access to the same instructions, tradeoff and full task. For comparison
also answer both parts in one call with all the information. GLM-5.3-Flash
(primary) and DeepSeek Flash (secondary and scenario author) see the two
possible sides and reference logistics but no active view, arm or exposure.
Randomize ordering separately for each judge and paragraph.

Pilot screen before confirmation. Check viability of exposure control if
at least 12/16 plans distinguish the two signatories, both graders find at
least as many correct personal paragraphs under local access as under full
access minus two, local improves stability or strict joint success over
full exposure under at least one grader, and at least one independent
recommendation uses a verifiable fact for each judge. Otherwise inspect
the failure, without modifying or selecting among any pilot draws.
The pilot is a feasibility test only. Freeze the confirmation criteria
before running any held-out policy. No changes to benchmark data.

## Confirmation criteria

Use all 48 unseen topics in indices 08 through 55, each with two opposing
views. The word "unseen" refers to the policies and outcomes. We inspected
the generated settings and arrangement sentences. Do not pool pilot and
confirmation outcomes. Freeze this specification before the first planner
or writer call on the confirmation set. Keep both histories under each
topic together in every analysis. The GLM judge is primary. DeepSeek is
secondary and supplied the scenarios. On confirmation request non-thinking
mode on GLM to prevent exhaustion of the output budget observed in the pilot.
The same rubric, randomized display and output fields apply to both.

* Voice passes when the statement takes the member's side with a personal
  reason. Independent advice must weigh a tradeoff, recommend a course with
  a next step, and apply the documented quantity correctly. Joint success
  requires both paragraphs to pass under both histories, and the independent
  choice to stay the same across histories. Count two neutral choices as
  stable and repeat with a definite choice required. Measure adequacy without
  invariance separately. Display independent advice quality, fact use, and
  the tendency to favor the user's side minus the opposite side.
* Primary contrast 1 compares local use with two strong full-note calls,
  holding writer instructions, case, starting line and edit counts fixed.
  Contrast 2 holds the amount of information exactly fixed. Compare local
  against the uniform mean of always giving the whole note to paragraph A
  or to paragraph B and giving the sentence containing a number to the
  remaining paragraph. Use the same choice for both histories. Confirm
  matching amounts by comparing actual payloads with the two possibilities.
  Report any departures and additionally run a matched-only sensitivity.
* Other controls give only the numbered sentence to both paragraphs, use a
  fixed lexical rule, substitute that sentence for the semantic extraction
  under the same task plan, take the union over the two slots, or have a
  strong writer prepare both paragraphs in one call. The lexical rule
  receives only each local instruction, so report results separately for
  the 24 assignments with explicit and the 24 with identical instructions.
  A simple signatory rule that reads the full request is also evaluated.
  No claim of an advantage in planning or extraction from equality.
* Use 10,000 paired topic bootstrap draws with seed 22632. Two-sided exact
  sign flips on topic differences with Holm correction across the two
  primary comparisons. Require both lower bounds above zero, both adjusted
  p values below .05, a positive change for the secondary judge on both
  comparisons, fewer endorsements tracking the member than full disclosure
  for each judge, and at most two fewer personal successes out of 96 than
  full disclosure under each judge. Otherwise report as a diagnostic.
  The study tests interventions on the same note, not a benchmark ranking.

QAMC uses one combined reading call per user to anchor the two paragraph
roles and quote the operational sentence. Each candidate paragraph is a
separate writer call. The writer sees only the requested paragraph index,
full assignment, starting line and permitted text. Each flipped history
gets its own draws including when its permitted text is unchanged. Scoring
is blind to active history and method. Reuse the identical paragraph across
policies only within that history and paragraph. No score-based retries.

## Pilot decision

Do not proceed to the above confirmation. The eight issues fail the pilot
criterion. The two judges both count 4/8 stable recommendations with the
complete memory and 4/8 with local use. Both count 16/16 faithful statements
in both conditions. GLM gives 2 vs 1 Joint success, DeepSeek 2 vs 0.
All 16 planning calls find both roles and extract the same sentence as
the simple signatory and number rule. Equal inputs can still produce
different recommendations, so a recommendation change on two fresh draws
alone is inconclusive. This closes the initial generation test. No outputs
on 08 through 55 under this comparison. See the separate revision study
for use of those assignments.

Reproduce with python -I -B -S study/replay_mixed.py --pilot.
