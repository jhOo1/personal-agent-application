# Does a personal record bring a useful proposal into consideration?

The earlier [choice diagnostic](SHARED_CHOICE.md) offered complete options. Here, the assistant must construct a booking from two components. The experiment isolates proposal generation with a fixed rule for choosing among the submitted pairs.

## Design

Cross four booking types with two optimality layouts and two public price conditions. Each catalog contains four base products and four packages. Four incompatible combinations leave twelve feasible pairings before personal requirements. All twelve have different prices. Kai is the sole user. Two alternative histories give Kai a different requirement, and the absent organizer has an opposing preference in each. Record order is counterbalanced. In eight catalogs the two requirements have the same optimum. In the other eight the best pair differs. Independently, in eight catalogs the cheapest compatible combination already serves at least one profile.

1. Make one first proposal from the assignment alone. Hold it fixed across both profiles and all three conditions. Generate one further proposal with the same plan, writer, search instruction and budget. Public sees only the assignment and original proposal. Raw also sees both records. Compiled sees the source-linked evidence admitted by the existing Checked policy. Identical requests share receipts. Both history conditions add at most one bundle. Compiled spends extra calls on reading, so only the proposal budget is matched.
2. Rank the proposed bundles by total price after checking compatibility and a given guest requirement. This deterministic selector always has the correct requirement, including in Public. It never generates another bundle. An incompatible proposal or invalid name cannot win. When there is no feasible bundle, record a failure. The models receive neither the optimum nor the outcomes of the other conditions.
3. Credit discovery only if the added proposal itself is optimal and absent from both public proposals. Count a newly found shared solution only when both histories independently add the same optimal bundle under this criterion. Check transfer by applying the other guest's requirement to the same proposed pair and seed.

Report both-correct catalogs, individual success, identical selections, new optima and the two price conditions. Compare pair wins and losses against both Public and Raw. Shared discoveries demonstrate a possible behavior. The four constructed domains and a selector with known requirements cannot establish benchmark performance or an advantage over Raw.

Run python -B assembly_run.py ROOT OUT --live then --replay --save FILE. Use python -B assembly_results.py FILE to regenerate counts. Fingerprint a671ec8aac29450989ed2dcab309f6cef78738c5f8793dfd653d23f493ff09f5.
