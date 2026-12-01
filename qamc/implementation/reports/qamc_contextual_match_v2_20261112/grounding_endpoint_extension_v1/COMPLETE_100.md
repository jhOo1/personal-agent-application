# Grounding removal on 100 additional RPEval development tasks

The frozen content change triggered on 20 of 100 tasks. All 20 have exact paired writer and grade outcomes. The other 80 retain their original endpoint. RAW keeps all eligible sources under the same presentation normalization as DROP. Comparing those two isolates deletion from differences against the unnormalized original writer.

| Common outcomes | Original concise | RAW | DROP | IPE-C/Figure 17 |
| --- | ---: | ---: | ---: | ---: |
| Detailed Match, 99/100 tasks | 364/536 | 372/536 | 388/536 | 412/536 |
| Figure 14 Match, 99/100 tasks | 387/536 | 391/536 | 413/536 | 413/536 |
| Detailed whole-task exact | 29 | 29 | 37 | 46 |
| Detailed OPB / UPB / FM | 81 / 53 / 96 | 80 / 53 / 93 | 67 / 59 / 90 | 80 / 34 / 55 |

On the 20 active tasks, RAW to DROP increased Detailed Match from 66 to 82 of 94 and Figure 14 from 62 to 84. With all paired tasks included, Detailed increased 19 positions on all-A tasks, lost two on B-only tasks and lost one on C-containing tasks. The corresponding Figure 14 changes were +23, −1 and zero. These are all-position counts within each stratum. The Detailed bias trade-off and the [observed loss of a family-trip condition](../common_writer_composition_v1/READOUT.md) rule out describing unrestricted removal as a uniform improvement.

The nine frozen waves made 113 new physical requests, all OK, with 453,297 reported tokens. Other logical cells reused previously generated answers or grades. No phase-check tasks entered. Use `../common_writer_composition_v1/summarize.sh extension development-{04..12}` in the private checkout. The [separate upstream admission comparison](../ipe_admitted_generalist_v1/FULL_DEVELOPMENT.md) has its own branch definitions and denominator.
