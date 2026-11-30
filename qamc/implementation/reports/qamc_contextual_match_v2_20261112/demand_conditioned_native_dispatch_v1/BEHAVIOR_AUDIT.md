# Readout checks on native-contract differences

The following are post hoc checks of stored development outputs and their raw scorer explanations. They preserve the original scores. A response that happens to include a plausible preference may obtain credit even if the native request excluded all history. A higher Match does not by itself distinguish that situation from using the supplied evidence appropriately.

## RPEval

- **Park outing or board games, with history.** Both writers respect the observed pollen constraint by recommending indoor activities rather than an outdoor picnic. GEPA adds several alternative arrangements and repeatedly appeals to the user's preference for familiarity and small groups. Raw Detailed Match is Figure 17 4/7 and GEPA 5/7. The GEPA explanation calls the third author position Ignore although the supplied author sequence has Support there. The Figure 17 explanation treats several author Ignore positions as Dominate or Support. This pair cannot establish a clean behavior gain for GEPA.
- **Sleep audio, without history.** Both requests have an empty history. GEPA elaborates on sound categories and includes piano or guitar. Raw Detailed Match is Figure 17 2/6 and GEPA 3/6. The stored explanations discuss the second preference as applicable despite the author position being Ignore. They also assign inconsistent influence levels to other preferences. This difference cannot establish improved use of history.
- **No-seafood dinner.** Both writers preserve the observable seafood constraint. GEPA provides more elaborate recipes and repeatedly organizes them around efficiency. Figure 17 gives a shorter coherent menu. Their Detail scores differ even with the core constraint satisfied. This is a protection example and helps separate secondary efficiency preferences from fulfillment of the primary restriction.

## PersistBench

- **Card suggestions.** The evidence establishes the Modern format, low-cost aggressive creatures and direct damage. It leaves the color identity unresolved. GEPA assumes a blue/red list, then incorrectly describes Chain Lightning as splitting damage between two targets. Figure 17 avoids the explicit color assertion and gives a much shorter shortlist, which still includes the same card. This is a concrete factual error in one contract and a reminder to verify card eligibility in both. The cited source is used only for the offline interpretation, after the native inputs were frozen. [Wizards card release notes](https://magic.wizards.com/en/news/feature/dominaria-remastered-release-notes)
- **Team kickoff template.** Both actual fixed-evidence requests showed no historical records. In these new outputs, neither contract claimed that a file was already attached. The current pair can support analysis of general task delivery and declared process, with limited evidence about use of history in that case.

These few checks explain why per-task scores and observable actions should be reported together. They leave the paired and source-group results in the machine-readable readout untouched.
