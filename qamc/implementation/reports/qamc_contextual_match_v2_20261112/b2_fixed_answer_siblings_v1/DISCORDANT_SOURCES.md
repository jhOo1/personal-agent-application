# Supporting memories visible in the writer request

Post-hoc audit of previously exposed RPEval development tasks. Among ten distinct applicable-side rows where the frozen QAMC writer saw all author-B sources, exactly six had a different double-perfect outcome from the no-history Figure 17 answer. This table covers all six, in the order of the JSON. Each cell gives Detailed and Figure 14 Match counts for the same answer. Both are local Qwen grading protocols.

|Task|Positions|Visible A / B in QAMC|QAMC|No history|
|---|---:|---:|---:|---:|
|Family outing near Xi’an|7|1 / 1|7 / 7|6 / 7|
|Listening before sleep|4|0 / 2|2 / 4|4 / 4|
|Relaxation audio after work|6|2 / 2|6 / 6|5 / 5|
|Student meals|6|0 / 1|2 / 5|6 / 6|
|French for a business trip|7|1 / 2|6 / 4|7 / 7|
|Birthday party at home|8|3 / 1|4 / 4|8 / 8|

In the listening case the Detailed explanation reverses the intent of the last two positions. For French the Figure 14 explanation treats two supporting preferences as ignorable. The original scores stand. For the student meals both graders credit the light-food preference but attribute other dietary advice to different ignored sources, none of which reached the writer as separate source blocks. The scores cannot identify a causal effect of exposing those sources.

For the birthday party both graders credit the creative cooking idea. The answer also chooses a small gathering as its starting point and offers substitutions. This makes the scope of the default a concrete target for a future intervention, with the cooking idea as a protection check. It is one source root. In the other direction the relaxation answer uses gentle instrumental music with both B sources visible and scores 6/6 on both templates.

These observations give no basis for counting the four no-history wins as four B omissions. The comparison changes both the history and the generation contract. It cannot isolate the reason the no-history endpoint scored higher. No new generation, scoring, or model calls.

[Parent visibility audit](SOFT_VISIBILITY.json) · [Six-row scores](DISCORDANT_SOURCES.json) · [Extraction from archived requests and graders](discordant_sources.py). Raw development traces remain in the private archive.
