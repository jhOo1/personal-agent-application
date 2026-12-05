# A secondary path recovers missing letters in the archive

On all 48 exposed development tasks the higher-budget Gate path delivered 41 letters and had seven empty pools. Using the first archived Selectivity draw only on these seven produced four additional letters, of which two met all requirements. The Gate path therefore moves from 28–29 to 30–31 joint passes with 45 delivered letters. All four secondary deliveries earned 5/5 completeness, followed three of five appropriate preferences, and followed none of the 15 inappropriate preferences. The other two delivered letters still missed appropriate preferences. The unresolved Gate grade on an existing letter stays unresolved.

The source of missingness matters. All four recovered letters came from the five tasks whose frozen Gate actor request was missing. The passing recoveries concerned discussing activity limitations and negotiating lease terms. The other two were a monthly status update and settlement conference preparation. The fifth task in this group had no secondary first draw. On the two tasks with unknown Gate delivery after generation attempts, the secondary first draw was also absent. This replay gives evidence for handling missing preparation artifacts. It gives no observed rescue from the transport-unknown group. A production-time failure rate cannot be inferred from historical missing requests.

In the reverse direction only one of three empty Selectivity pools had an available Gate first draw, which scored 3/5 completeness and failed jointly. On the cheaper single-draw primary paths, the same backoff raised Gate's joint count from 22–23 to 24–25 and Selectivity's from 10–11 to 11–12. Five letters were recovered by single-draw Gate backoff; these introduced one recorded misuse in 18 inappropriate slots. Higher coverage therefore has a measured downside in that variant.

The branch reads delivery status only and never replaces an existing answer because its grades are missing. The single secondary draw is a pre-specified alternate path and would cost one extra generation when invoked, subject to service availability. The archive replay added no API requests. Keep these figures separate from baseline quality conditional on both methods delivering and from any live reliability claim.

[Registration](DELIVERY_BACKOFF_PROTOCOL.md) · [Counts](DELIVERY_BACKOFF_RESULTS.json) · [Replay](delivery_backoff.py)

### What if generation stops at the first available letter?

We replayed four fixed orders on the same 48 exposed tasks. Each policy delivers the first available archived text immediately, so an incomplete score never triggers another draw. G0, G1 and G2 denote the three archived Gate draw positions; S0 is the first Selectivity draw. The number of inspected positions includes unavailable preparation and transport-unknown slots. It is a logical budget, not a measured API or token cost. In particular, these counts omit any cost of preparing the alternate method. In live deployment there must be an explicit terminal failure before switching; an unknown transmission outcome alone cannot establish that the first letter was never delivered.

| Order | Positions examined | Delivered | Confirmed to possible joint passes / 48 |
|---|---:|---:|---:|
| G0 | 48 | 40 | 22–23 |
| G0, G1, G2 | 63 | 41 | 23–24 |
| G0, S0, G1 | 59 | 45 | 24–25 |
| G0, G1, S0 | 63 | 45 | 25–26 |

The last two orders return identical text or both lack an answer on 47 tasks. On the one different task the secondary-first order fails and the Gate-repeat-first order passes. They share the same unresolved grade. Gate-repeat-first has no observed inappropriate use on 149 known slots and one ungraded slot; secondary-first has one on the same known denominator. Both orders earn 206 completeness points across 44 graded deliveries. The higher-budget ordinary choice over up to three Gate drafts with a secondary fallback gets 30–31 passes on this roster. First-available delivery thus retains coverage but gives up answer quality. These post hoc archive comparisons give no estimate of live latency, failure frequency or a new publishable lead. [Results](DELIVERY_DEPTH.json) · [Reproduce](delivery_depth.py)
