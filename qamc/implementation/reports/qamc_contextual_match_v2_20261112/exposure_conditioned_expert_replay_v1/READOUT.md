# Evidence coverage and the value of substituting an expert

The group-out router selected the incumbent on every assignment. Both Qwen-adapted grading templates remain at 715/818, with zero improvement. We replayed 150 jointly scored development tasks across 35 conservative source groups from 151 assignments, comparing against reconstructed RP, IPE-C/Figure17, MemGate/Figure17 and released MemAdapter under adaptation. Each held-out decision used only the final writer input's exposure state and decisions scored in other groups. Among the 150 assignments, 84 used explicit empty personas, 40 had sparse verbatim coverage and 26 had dense coverage. No competitor met the frozen two-template improvement condition for any applied branch. These are already-exposed groups; this replay does not measure independent generalization.

There is room to improve individual mixed-history answers. We examined all 91 tasks with at least one author-applicable record. A strict opportunity means at least one of the four stored alternative answers scores higher on **both** templates. A different competitor can furnish the witness in each row.

| Applicable source exposure in incumbent writer | Tasks | Strict opportunities |
|---|---:|---:|
| No applicable record appears verbatim | 29 | 7 |
| Some appear verbatim | 20 | 3 |
| All appear verbatim | 42 | 2 |

The largest count includes three versions of the same Korean wedding language-learning query. Two other opportunities concern family trips. On the Hainan and Qingdao histories with no verbatim applicable record, reconstructed RP separately improves 6 to 7 matches on both templates. A different history for the **same Qingdao query** has partial exposure and the stored MemAdapter answer improves 6 to 8 on both. Where all applicable evidence already appears, MemGate improves 5 to 6 on a park gathering and RP improves 3 to 4 on a living-room furnishing task. Raw examples and answer records remain in the restored research checkout.

These gains concern whole-answer Match and could come from an ignore position. Verbatim matching misses paraphrases. Both qualifications matter before attributing any win to a selector or writer. On a separate [masked comparison](../six_call_behavior_v1/READOUT.md), three of four agreed driving-preference losses occurred despite literal exposure. The two measurements support checking actual recommendations on the paired travel histories before building a family-travel component. They provide no basis for changing every travel task, restoring all its history, or adopting this router.

The audit reused existing answers and scores, with zero model calls. The presence of an alternative that scores higher is retrospective. The algorithm cannot see author applicability, previous scores or which answer wins for its current task. No independent records were used. Reproduce the [aggregates](RESULTS.json) with run.sh and the restored checkout. Its optional --inspect flag prints the exposed task and competitor matches locally. The [registered decision rule](PROTOCOL.md) precedes calculation.

### Equal weight per source

On the same 150 tasks and 818 positions, compute the paired Match rate difference within each of 35 conservative source groups, then average the 35 differences equally. Against IPE-C, integrated QAMC gained 8.10 percentage points on Detailed and 9.09 on Figure 14. The Detailed group win/tie/loss counts were 21/12/2 and Figure 14 counts were 21/13/1. Omitting each group in turn left differences of +6.99 to +8.70 and +7.93 to +9.60 points, respectively. These ranges measure sensitivity to one group's inclusion on this exposed panel. They do not estimate uncertainty on new sources. [All four opponents](GROUP_SENSITIVITY.json). Run the archived launcher with the original checkout and the second argument `--group-sensitivity`.
