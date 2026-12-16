# Can one call replace the second reader after selection?

## Prespecified development comparison

The extra-profile study suggested a simpler execution rule. Preserve the
ranking and the original decision to withhold a single preference. If the
order puts optional use first and decisive use second, send the raw record
to the same direct writer as in PROFILE_TEST. No plan, decision labels,
references or verified links enter that call. The writer may rank only
options that meet the request. Keep all other outputs byte-for-byte.

Evaluate all 42 selected presentations in the release (21 explicit and
21 implicit) and all 20 in the separate role-balanced study. The prior
policy rewrote 34 and 15 of these. Report both panels separately, without
pooling or treating these previously observed questions as an independent
confirmation. The 37 extra profiles that motivated the test do not enter it.
Reuse the original Qwen grade on identical answers and otherwise apply
the same Qwen single-profile evaluator. Keep primary request clusters,
paired gains and losses, severity and underuse. No regeneration by score.

Promote the simpler branch to independent confirmation only if it matches
or improves whole-answer count on each panel, improves at least one,
does not lower the explicit single count, and neither panel has higher
mean severity or underuse. The general route, multiple-preference answers,
letters and persistent-memory responses stay frozen. This test does not
estimate the effect of changing the ranking. Otherwise retain the current
algorithm. Report the strong alternative alongside the deployment choice.

Run `python -B selected_direct.py ROOT OUT ASSETS` for the offline roster.
Use `--live` to collect, then `--replay --save selected_direct.json`.
Policy `2fdc75a83cc4b00a6f973451ac43a5a6bfeb9a11fb1d58436ff2d5e8a899616d`.
Inputs `3e3a79dae4c405120f10d35ed0abd6ee9b348f4f9fc6a03e437352f86af88938`.

## Paired results

All 62 selected calls and grades replayed. The other 558 release and
220 balanced outputs are shared. The unit is a presentation, clustered
by the original question in 10,000 paired resamples.

| Panel | Current | Direct | Gains / losses | Difference, pp [95%] | Underuse change [95%] |
|---|---:|---:|---:|---:|---:|
| RPEval /600 | 470 | 474 | 8 / 4 | +0.67 [−0.46, 1.85] | −0.062 [−0.11, −0.02] |
| Balanced /240 | 204 | 207 | 4 / 1 | +1.25 [−0.42, 2.92] | −0.075 [−0.15, −0.02] |

Single explicit accuracy rises from 127 to 129 of 150. Single implicit
accuracy rises from 128 to 130 of 150. The 34 release positions with
previously verified uses total 30 correct under each policy. On the other
eight, the one-call alternative gets six correct versus two. In the balanced
study the corresponding counts are 14 vs 15 and five vs one.

The prespecified decision is to test the simpler rule on independent
examples. Accuracy intervals include zero. The overall decline in
underuse is clearer. These results do not replace the frozen main table.
Reconstruct with `python -B selected_direct_results.py selected_direct.json`.
