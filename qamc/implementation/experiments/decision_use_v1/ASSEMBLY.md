# Does a personal record bring a useful proposal into consideration?

The earlier [choice diagnostic](SHARED_CHOICE.md) offered complete options. Here, the assistant must construct a booking from two components. The experiment isolates proposal generation with a fixed rule for choosing among the submitted pairs.

## Design

Cross four booking types with two optimality layouts and two public price conditions. Each catalog contains four base products and four packages. Four incompatible combinations leave twelve feasible pairings before personal requirements. All twelve have different prices. Kai is the sole user. Two alternative histories give Kai a different requirement, and the absent organizer has an opposing preference in each. Record order is counterbalanced. In eight catalogs the two requirements have the same optimum. In the other eight the best pair differs. Independently, in eight catalogs the cheapest compatible combination already serves at least one profile.

1. Make one first proposal from the assignment alone. Hold it fixed across both profiles and all three conditions. Generate one further proposal with the same plan, writer, search instruction and budget. Public sees only the assignment and original proposal. Raw also sees both records. Compiled sees the source-linked evidence admitted by the existing Checked policy. Identical requests share receipts. Both history conditions add at most one bundle. Compiled spends extra calls on reading, so only the proposal budget is matched.
2. Rank the proposed bundles by total price after checking compatibility and a given guest requirement. This deterministic selector always has the correct requirement, including in Public. It never generates another bundle. An incompatible proposal or invalid name cannot win. When there is no feasible bundle, record a failure. The models receive neither the optimum nor the outcomes of the other conditions.
3. Credit discovery only if the added proposal itself is optimal and absent from both public proposals. Count a newly found shared solution only when both histories independently add the same optimal bundle under this criterion. Check transfer by applying the other guest's requirement to the same proposed pair and seed.

Report both-correct catalogs, individual success, identical selections, new optima and the two price conditions. Compare pair wins and losses against both Public and Raw. Shared discoveries demonstrate a possible behavior. The four constructed domains and a selector with known requirements cannot establish benchmark performance or an advantage over Raw.

Run python -B assembly_run.py ROOT OUT --live then --replay --save FILE. Use python -B assembly_results.py FILE to regenerate counts. Fingerprint a671ec8aac29450989ed2dcab309f6cef78738c5f8793dfd653d23f493ff09f5.

## Outcomes

| Search input | Optimal /32 | Both optimal /16 | Same answer /16 | New optima /32 | Both optimal when requirements diverge /8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Public | 22 | 8 | 16 | 0 | 0 |
| Raw | 30 | 14 | 9 | 8 | 6 |
| Compiled | 27 | 12 | 12 | 5 | 4 |

The first proposal already supplies the common optimum in all eight shared catalogs. This leaves no chance of adding a new shared optimum. On different-optimum catalogs, Public always produces the same final choice for both guests, and never satisfies both at minimum cost. Compiled gains four pairs over Public and loses two to Raw. The compiler admits the intended guest in 21 of 32 views and the organizer in none. Across the eight catalogs where the cheapest compatible bundle can serve at least one profile, Public, Raw and Compiled solve 12, 16 and 14 of 16 presentations. For the other eight catalogs the corresponding counts are 10, 14 and 13.

All second proposals parse, differ from their seeds and satisfy the public compatibility rule. None of the new optimal additions is feasible for the alternative guest. For transfer, compare the newly proposed bundle itself with the other requirement. A selector could otherwise fall back to the public seed and appear to transfer an idea the personal record never supplied.

This diagnostic supports an effect of personal information on the candidate set. To test shared discovery, a more informative design would feature multiple equally plausible pairs of requirements within a single catalog. Then a single first proposal cannot already solve every shared case.

See the [proposals](assembly.json) and [deterministic scoring](assembly_stats.json). To verify use python -B assembly_results.py assembly.json --check assembly_stats.json.

## Complementary catalogs with three possible shared solutions

Keep the proposal code, input conditions, two-candidate budget, deterministic selector and four types of purchase. Generate eight new catalogs with six possible requirements each. Draw component attributes, prices and blocked combinations from a fixed seed. Keep the first draw with twelve distinct compatible prices and exactly three different optimal bundles, each serving two of the six alternative requirements at minimum cost. This is selection on the constructed price structure, before any model response. A public seed and one public addition can jointly cover at most two of the three optima.

Run all six histories against each catalog. Count a shared discovery only when each of the two corresponding histories adds the exact same optimum missing from both public proposals. Also count one-sided additions, where the other user could equally benefit but only one search finds the optimum. Report per-profile success, same-choice and both-correct counts for all three shared and twelve different pairs per catalog. Pairs overlap and are descriptive. Compare the number of profiles solved in each of eight catalogs against Public and Raw. This is a separate mechanism test with known constraints at selection, outside the three benchmark tables.

Run python -B assembly_many_run.py ROOT OUT --live followed by --replay --save FILE. Frozen fingerprint 08bf44329e77b00c62fb8726594ad4330039584fd9bc470401312024facf4e9e.

### Outcomes on the complementary catalogs

Every catalog has one shared optimum absent from the two public proposals. In five of these eight cases, the two histories under Compiled each add that optimum. A single history finds it in two more cases. In the last case neither history finds it. Raw adds it under both histories in all eight cases.

| Proposal input | Correct /48 | New optima /48 | Both correct on shared /24 | Both correct on different /96 | Both discover a missing shared option /8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Public | 32 | 0 | 16 | 32 | 0 |
| Raw | 48 | 16 | 24 | 96 | 8 |
| Compiled | 43 | 12 | 20 | 78 | 5 |

Consider catalog 0-0. The public search proposes Sky with Ash and Sky with Gem. One guest needs a projector and another needs a remote presenter. Each compiled search introduces Ivy with Fox for 51 credits, the lowest compatible price for either profile. The two final choices coincide, yet each history changes the proposal set.

Compiled improves on Public in seven catalogs and falls behind in one. It ties Raw in five and trails in three. The compiler admits the intended guest in 41 of 48 histories and the organizer in none. None of the proposals is malformed, repeated or incompatible. These data identify a discovery effect under a fixed selector and also show that direct access to both records is sufficient in this construction.

Recompute the [second analysis](assembly_many_stats.json) from the [paired proposals](assembly_many.json) using python -B assembly_many_results.py assembly_many.json --check assembly_many_stats.json.
