# Which part of the sleep-audio result survives a writer-controlled comparison?

The two cases suggested during review have different queries and cannot serve as one another's control. We checked the actual QAMC-P terminal input and the archived fixed-writer KEEP/EMPTY experiment on exposed development tasks.

| Task | Deployed terminal exposure | Matched positions, KEEP vs EMPTY |
|---|---|---|
| implicit/029, after-work audio without scrolling | Empty persona list, no intent string supplied to the writer | Neither arm present for this task in the fixed-writer Qwen rescore |
| implicit/082, bedroom relaxation with a no-speech restriction | M0 and M1; both assigned grounding, influence B and C respectively. No M2 or expression guidance. | 3/3 vs 2/3 under both templates |
| implicit/024, identical query and current facts to 082, different history | See the receipt export | 4/4 vs 4/4 under both templates |

On 029 the archived capability experiment did expose nature recordings. That experiment considered using a pre-existing recording as a concrete starting point if it was still available. This history was absent from the deployed QAMC-P writer's request. The older experiment cannot establish that QAMC-P transformed the podcast source into a negative instruction. [Earlier behavior audit](../b2_capability_release_v1/BEHAVIOR.md)

On 082 both corrected Qwen grading reasons for KEEP credited ignoring the fast-music source. Both EMPTY reasons locate the lost match at the no-speech restriction. KEEP leads with uninterrupted nature sounds, screens out spoken introductions and recommends offline playback. EMPTY offers spoken relaxation or stories. KEEP still offers optional piano. One historical record favors gentle piano, while the more restrictive record asks for pure nature sounds and emphasizes the disruption caused by voices. A perfect aggregate grade leaves that distinction unresolved. The observed benefit is for changing the whole packet, including guidance, with a fixed writer; it does not isolate a single source or guidance channel.

On 024 both treatments offer nature sounds and spoken options. Both templates accept both deliveries. Identical task wording thus supports different decisions about spoken audio under the two histories. No general rule suppressing speech or piano follows from these cases. For future action-level evaluation the discriminating observation is whether spoken content is offered to the requester, together with whether the current history rules it out. This check adds no new generations or grades.

[Receipt bindings and scores](SLEEP_CONTROLS.json) · [Extraction](sleep_controls.py) · [Deployed-wire reconstruction](capture.py)
