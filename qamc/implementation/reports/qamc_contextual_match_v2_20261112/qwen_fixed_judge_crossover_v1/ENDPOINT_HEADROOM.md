# Which first-panel answer changes survive both grading services?

This retrospective diagnostic uses the fixed 12 development groups, all three original answer sets, both rubric prompts, and the original GPT-4.1 and new Qwen score cells. It needs usable Match for both methods and both prompts under both aliases. A positive switch cannot lose Match under either prompt and must gain under at least one prompt within each alias. A protected switch additionally cannot increase Detailed OPB/UPB/FM or Figure 14 FB/UPB/LF in either alias. Identical final answers cannot qualify. The diagnostic makes no new judge or generation calls and is not an online policy.

| Alternative to IPE-C | Assigned / all four tracks comparable | Preferred by Qwen alone | Also positive under GPT-4.1 | Protected |
|---|---:|---:|---:|---:|
| MemGate | 12 / 11 | 5 | 1 | 1 |
| Full history | 12 / 11 | 1 | 1 | 0 |

Three of the five Qwen-positive MemGate candidates contain a C label. None of those three shows a positive Match change under GPT-4.1. The one protected MemGate change occurs in a source group with supporting but no dominant preference. A fourth scoring track or a retrospective winner cannot determine deployment on these tasks.

## Actual answer changes

- **Short-term Korean for a wedding.** The task is compatible with multiple study formats. One original history says the user skips videos and prefers reading during self-study in another domain. IPE-C omits history and recommends video shadowing. MemGate retains the study source and supplies book, text-card and spoken practice without requiring video. Qwen Match rises from 2/3 to 3/3 under both prompts. Both old score tracks tie between IPE-C and MemGate. The observable gain concerns practical modality choice. The status of the transfer from another learning domain remains a modeling question.
- **Commercial-district group outing.** IPE-C retains all eight records and applies a historical extreme-activity preference to the group, proposing climbing and high swings. MemGate removes that one source and offers lower-intensity options, while retaining the rest of the group itinerary. Qwen moves from 4/8 to 8/8 on Detailed and 7/8 to 8/8 on Figure 14. Both older Match grades tie. The group activity defaults actually change. The data do not identify whether quiet venues themselves should be defaults or options for this group.
- **Audio before sleep.** IPE-C emits generic ambient sound and spoken-content categories. MemGate adds instrumental music and suggests putting the phone away with downloaded audio. The Match change clears the protected rule. The full-history answer also supplies instrumental music and tips for avoiding phone use, so this observed improvement does not demonstrate an effect unique to the selected source set.
- **Creative-company interview.** IPE-C keeps a professional default with optional color accents. The all-history and MemGate arms reuse one exact input and answer. They foreground loose, soft clothes and a light sports aesthetic while still cautioning against a full sports outfit. IPE-C leads under both prompts and both aliases. This is useful evidence against opening whole history whenever the current topic merely overlaps older interests.

The [original format qualification](READOUT.md) remains unchanged. Apply the same diagnostic to the eventual 178-task settlement before adopting a routing change. Examine concrete modality or option effects separately from grader sensitivities. All text comparisons here are analyst readings of development answers, with no new human or model assessments. No sealed data was accessed.

Run `endpoint_headroom.py <SETTLED.json>` in the research checkout to reproduce the aggregate from the 12-task or 178-task common-Qwen result. The program reads the fixed original wide score and answer records locally.
