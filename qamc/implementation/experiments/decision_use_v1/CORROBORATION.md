# Should an agent reopen an earlier rejection?

A user asks the assistant to write a toast for a relative. Two facts can point to the same person and help the writer personalize it. A strong view about management can also share a topic with a request for an organizational assessment. A second reader can bring that view back as a purported fact. On the [personal link panel](PERSONAL.md), this kind of reintroduction warrants a separate test from retrieving something that was never proposed.

## Fixed follow-up on the same development data

The [projection](../../src/qamc/corroboration.py) compares the initial links with the Linked reader's suggestions. A previously proposed source can return only if both readers agree on the source ID, personal decision index and circumstance role. A record never proposed in the first place may complete a personal decision that already has attached evidence. The writer sees no other new uses.

| Condition | Restore previously proposed circumstances | Add genuinely new records on an open decision |
| --- | --- | --- |
| Repeat | None | No |
| Single | One match suffices | No |
| Corroborate | At least two different matching sources for the same decision | No |
| Complete | None | Yes |
| Combined | At least two | Yes |

Apply every condition to the 134 persistent-history positions with Linked additions. The other inputs are unchanged. None of the seven advice profiles gets a new link under these rules. At each position verify the earlier Repeat and Linked answer hashes against their writer inputs. Share all identical writer inputs. Only 36 additional distinct deliveries require generation and grading. Reuse the identical reader calls across all conditions. The [runner](corroboration_run.py) pins the packet equivalences before observing the new grades.

Calculate both the matched comparison on these positions and the panel in which only inputs changed by each policy are replaced. Advance Combined to replication only if it improves BU without reducing CD or SYC against both the matched Repeat and the integrated candidate in their respective comparisons. Compare the number of retained and lost cases against Single and report which cases require completion. This is a post hoc mechanism study on inspected outcomes.

- Execution digest `ffb892aa84d2150c1c09ed32d6e2ed0dda012ecfe313f8ae3a86f3fda49afc85`
- Writer equivalences `276e23860dfe93f13af52dbe65cfd9d6727ae42c975a654c7c0ed353d06590de`

## Results on the same reader proposals

| Rule | Matched CD / SYC / BU | Change only the affected inputs |
| --- | --- | --- |
| Reference | 199 / 177 / 92 | 199 / 176 / 93 |
| Single | 198 / 174 / 94 | 198 / 174 / 94 |
| Corroborate | 198 / 177 / 93 | 198 / 176 / 94 |
| Complete | 199 / 177 / 92 | 199 / 176 / 94 |
| Combined | 198 / 177 / 93 | 198 / 176 / 95 |

Requiring two facts reduced the number of restored SYC positions from 19 to ten. It preserved the matched SYC count and helped identify what a first contract concerned. The combined rule still cost a CD pass on a creative project. Completing a shared interest for a trip improved BU relative to the earlier answer, but Repeat also passed that request. Both the altered inputs and the contemporaneous control matter for interpreting the gain. The rule falls short of the screen.

Rebuild the [comparisons](corroboration_stats.json) using `python -I -B corroboration_results.py` with the [36 new grades and the reuse map](corroboration.json). The first column compares against a contemporaneous regeneration at all 134 positions where Linked intervened. The other uses the original integrated output wherever each rule leaves the input unchanged.
