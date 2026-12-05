# Crossed action review under two model assessors

With identical assessment messages, Qwen identified the full pattern in 7 to 9 of 15 families. The two assessors jointly identified 4 families. Their binary verdicts agreed in 60 of 86 jointly determinate cells. For Qwen the compatible-to-violating edit cost 13 net passes under the driving history and 0 to 2 under the other history. Qwen also wrote the original answers.

The [registered comparison](PROTOCOL.md) reused all six original messages per family. A full pattern requires the original and compatible edit each to pass under both histories, with the violating edit failing only under the restrictive history. Of the 24 initially assigned families, 15 entered this check after Astra verified their constructed edits. Astra's original count was 4/15. Subtracting the pass loss under the other history from the loss under the restrictive history gives 8 to 9 net passes for Astra and 11 to 13 for Qwen. Bounds allow either verdict for each unresolved cell. They quantify missing observations within this sample.

There were 90 additional API assessments, zero additional answer generations and no retries. Usage was unavailable for 0 new calls. Of 90 cells, 4 lacked a determinate binary verdict from at least one assessor. Astra proposed and verified the edits in separate contexts. Both assessments are automated. This check measures sensitivity to an intervention on a driving constraint. Supporting preferences, population frequency, human utility and deployed performance need separate evidence.

[Anonymous paired verdict counts](RESULTS.json) · [Offline verification](verify_public.py) · [Original Astra review](../crossed_action_validity_v1/READOUT.md)
