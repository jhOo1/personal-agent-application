# Who gets to influence a decision?

A personal agent can have relevant information about the wrong person. The request to choose a restaurant for a client leaves room for the client's tastes. Asking for a restaurant that both people would enjoy also opens a role for the host's tastes. A lecture on setbacks does not itself invite the lecturer's financial history. These examples motivate a second development test after the first cross-domain reversals.

## Policy fixed before the second test

1. Read the assignment without history. Generate a list of affected parties, aspects open to personalization and acceptable evidence types. Optional tastes and writing preferences qualify even when the request is answerable without them.
2. Reuse the task plan and proposed source spans from the first test. Start from its Scoped packet. Exclude links that cannot match any open evidence type. A second reader matches surviving links to specific parties and aspects. An absent match removes both the source span and the instruction derived from it. The matcher has no permission to add, rewrite or move evidence.
3. Write from the resulting packet, with the original task, decision list and writing prompt unchanged. Reuse the old answer only when the input is identical. Reuse a grade for an identical answer and grading request.

The new operation is an additional restriction on already admitted evidence. Any improvement in beneficial use over v4.1 could also come from the shared planner and reader. Compare Bound directly with Scoped to measure what this restriction changes. Both projections are available from the same calls, and each allows one final answer. Logging the extra reader calls separately matters for comparing actual inference cost.

## Evaluation

Use all 120 development tasks, including the pilot, with the same draw and scoring rules. Report paired wins and losses within each track. Cross-domain restraint is the primary target for the second test. Prefer Bound to Scoped only if it recovers cross-domain passes, preserves or improves the track-balanced mean, and loses at most one beneficial-use task. Check how often the controller drops all evidence. No new grades affect input selection.

For integration, restrict the intervention to the existing general advice path with records. Preserve correspondence, reusable tasks and the v4.1 specialist exactly. The dry routing check finds 478/500 eligible PersistBench tasks, 52/600 RPEval requests and 0/390 BenchPreS request-profile pairs. Report the mixed policy separately from the direct 120-task test. Examine the 52 advice requests with fresh paired generations under the same grader before considering a larger run. A routing check by itself is not an accuracy result.

Run with the same private ROOT and OUT used for the fully populated first comparison. An offline dry pass can also check the completed portion of an ongoing comparison.

~~~text
python -B test_binding.py
python -B routing_check.py PRIVATE_RP_ZIP PRIVATE_RUNS_FOLDER
python -B bind_dev.py ROOT OUT
python -B bind_dev.py ROOT OUT --live
python -B bind_dev.py ROOT OUT --replay
~~~

The original 181-task partition stays out of development. This document records the development choice, not a new benchmark claim.
