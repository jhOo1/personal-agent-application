# Can other letters from a known profile select the stronger writer?

On 31 paired development letters from eight profiles, choosing whichever writer had the higher total completeness on the *other* tasks of the same profile underperformed always using Strong Gate. A tie or empty history defaults to Gate. Every evaluated letter was excluded from its own choice. Both writers' grades come from the same fixed-letter comparison. This is a retrospective capacity check for profile specialization. The rule uses historical development outcomes and was never deployed.

| Source of grades for choosing a writer | QAMC letters selected | Archived completeness /155 | Figure 13 completeness /155 |
|---|---:|---:|---:|
| Always Strong Gate | 0 | 151 | 138 |
| Other letters, archived scores | 2 | 149 | 137 |
| Other letters, Figure 13 scores | 6 | 150 | 134 |
| Always QAMC | 31 | 141 | 134 |

Both presentations use Qwen. Only one letter strictly favored QAMC on both. Six letters across four profiles favored QAMC on at least one presentation and tied or won on the other. Switching only those six using the observed grades would recover 2 archived points and 6 Figure 13 points over Gate. Those gains are an oracle restricted to switches with no loss on either presentation for each individual letter. They are unavailable at inference. The panel does not establish an upper bound for producing new letters.

For completeness, retain Gate as the writing reference. The observed profile-level scores provide no reason to add this lookup to the router. An actionable improvement would have to distinguish differences within a profile, generate better content, or both. The campus safety task illustrates why a higher completeness grade still needs a factual check. Gate offers a concrete inspection request and also introduces a blocked walkway absent from the source. Neither grading prompt can establish the walkway from the letter and task alone. This replay measures completeness only. Preference adoption, misuse and factual fidelity require separate evidence. The 34 typical tasks, 44 review tasks and sealed inventory were outside the replay.

[Original letter and grading comparison](READOUT.md) · [Paired ordering and five cases](CASE_AUDIT.md) · [Replay from the private frozen receipts](profile_transfer.py)
