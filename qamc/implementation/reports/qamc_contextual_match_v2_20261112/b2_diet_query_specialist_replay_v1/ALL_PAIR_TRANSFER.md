# How often is an applicable-side KEEP answer a shared answer on the full roster?

Across all 86 same-request pairs with one all-ignore history and one decision-driving history, 11 applicable-side KEEP answers demonstrably serve both histories, 69 fail and six are unresolved. The observed first-draw count therefore lies between 11 and 17 inclusive (12.8%–19.8%). These are identification bounds on reused development pairs. They do not describe uncertainty for a new writer draw or new source.

The original 15 confirmed KEEP gains supplied all 11 known shared answers and four known cross-history failures. Outside those 15, another 65 first-draw answers failed on their own applicable history under at least one Qwen template. They cannot satisfy both histories, regardless of their ignore-side grade. Five other pairs have a full applicable-side pass but no crossed grade in this calculation. One pair has an unresolved applicable-side grade. This accounts for all 86 without imputing a missing grade. It also explains why the conditional 11/15 cannot be used as a benchmark-wide frequency.

Two previously scored task-only writer configurations supply a shared answer on six pairs in their union (four from Figure 17, two from CLOSED_E, disjoint). Both controls fail on 79 pairs, with one unresolved. Taken together, those controls and the 11 confirmed applicable-side witnesses demonstrate at least one shared answer on 16 distinct pairs. The remaining 70 have no demonstrated witness in this union; other generated answers may succeed. A reader should not infer that 70 requests require different answers.

Reproduce the full fixed-text control rows in the restored checkout with `python gain_fixed_controls.py --all-pairs`. The option retains every driving-history pair before checking fixed-answer text and wire equality. Run `python all_pair_transfer.py` on the public rows to reproduce the bounds. No new generation or grading calls.

[Control rows](ALL_PAIR_FIXED_CONTROLS.json) · [Own-history grades](QWEN_WRITER_CORRECTION.json) · [Crossed grades](GAIN_TRANSFER_RESULTS.json) · [Computed bounds](ALL_PAIR_TRANSFER_BOUNDS.json)
