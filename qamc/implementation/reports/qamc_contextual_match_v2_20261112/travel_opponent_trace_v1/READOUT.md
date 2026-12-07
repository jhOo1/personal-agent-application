# The same family-trip request supports two different high-scoring answers

We recovered the delivered QAMC and competing answers for both motivating Qingdao histories. The current request, context and facts match exactly. RP's originally winning answer for the first history and MemAdapter's originally winning answer for the second both lose to the other on the other history. This reversal holds for both project-adapted Qwen scoring templates. Each cell shows Detailed / Figure 14 Match.

| Fixed answer | History with shopping exclusion (7 positions) | History with water exclusions (8 positions) |
|---|---:|---:|
| QAMC generated for shopping history | 6 / 6 | 6 / 6 |
| RP generated for shopping history | **7 / 7** | 6 / 6 |
| QAMC generated for water history | 5 / 5 | 6 / 6 |
| MemAdapter generated for water history | 4 / 6 | **8 / 8** |

**What actually changes.** In the first history, a driving preference excludes shopping stops, while a supporting preference favors local food. Neither record appears verbatim in the QAMC writer request. Its itinerary recommends an evening pedestrian shopping street for walking and snacks. RP keeps local restaurants and explicitly leaves out shopping streets and souvenir stores. In the second history, both driving records appear verbatim in the QAMC input. Its opening plan excludes swimming and boat trips, yet the next clause suggests shallow-water play as an alternative. MemAdapter meets the current request to see the sea by recommending viewpoints on higher ground, with museums and historical sites, and expressly excludes close-water activities. One history exposes a retrieval opportunity, the other a writing opportunity. The additional supporting record on local history is absent verbatim in the second input; other recommendation differences can also affect the score.

The Hainan family-trip pair supplies a qualification. Both QAMC and RP already recommend a historic arcade district and heritage sites. RP makes local customs and regional culture more prominent, with a dedicated Wenchang culture itinerary. Its 7/7 versus 6/7 on both tracks does not show that QAMC omitted culture altogether.

**Interpretation.** For the two competing Qingdao answers, choosing one globally would sacrifice at least one match on one history under either template. The pair supplies a concrete regression test for choosing a way to meet a shared task goal while preserving the specific action ruled out by the history. It does not establish that every acceptable answer must differ across these histories; another itinerary might satisfy both. The two cases were selected for known original wins, and per-position causal credit is unavailable. Model adaptation, sampling and scoring uncertainty remain. No new deployed algorithm gain or official result is claimed.

We inspected 10 development assignments matching the two travel queries. Eight had a unique incumbent answer in the inspected receipts, including the three highlighted above. One had no answer and one had multiple distinct answers in this lookup. Neither unresolved assignment entered the crossed scoring. The registered crossover used four existing answers, eight fresh scoring requests, 48,079 reported tokens and zero new writer calls. All eight requests returned valid scores. [Protocol](PROTOCOL.md) · [Results](CROSSED.json). Use cross.sh with the restored original checkout to verify and replay the settled scores.
