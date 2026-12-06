# Locating single-preference losses in saved development answers

We joined each original IPE-C route to four saved outcomes on the previously exposed single-preference bridge. Of 24 assignments, 21 have all four grades. Each column below is mutually exclusive. This analysis uses the original Qwen Detailed adaptation. IPE-C is the historical specialist; the current QAMC-P has a separate evaluation.

| Author role | IPE-C passes | Other RP endpoint alone suffices | Both RP endpoints fail, an external answer passes | All four fail |
|---|---:|---:|---:|---:|
| Ignore | 2 | 0 | 1 | 0 |
| Support | 8 | 0 | 1 | 0 |
| Drive | 4 | 2 | 2 | 1 |

Here “other RP endpoint” holds the writer contract fixed and switches the original history **and** its usage instruction together. A passing external answer can differ in evidence processing, prompt and sampled wording. The 20/21 union is an upper bound conditional on these exact saved answers. No deployable selector has achieved it here.

**Where the difference enters the request.** In the plant-based protein example the historical IPE rank opened history, while RP's actual final instruction assigned B to the sole record. The record explicitly excluded animal products and byproducts. RP prioritized plant foods, then offered eggs, yogurt, meat and seafood as alternatives. Des2Gen and MemAdapter stayed within plant foods and both passed. The three-way discrepancy between admission, the actual instruction and the delivered options rules out a closed gate in this case. The archive does not isolate the effect of instruction strength from that of writing. In the Japanese-food example, by contrast, switching to the existing history endpoint already sufficed. The omega-3 task failed on every one of these four paths.

**What a fixed substitution buys.** Keeping the RP draft on open routes and always using MemAdapter on the former empty routes yields 17/21 (three gains, zero losses vs IPE-C). Always using MemAdapter also scores 17/21 on this intersection. Always substituting Des2Gen on the empty branch gives 16/21 (three gains, one loss). Only three author-A cases have complete data. Neither substitution provides a reason to replace QAMC-P or establishes protection against overuse. Selection of this panel and reading its saved outcomes were retrospective. No additional model requests or access to confirmation material.

**Decision for the next causal test.** The informative comparison for an already-admitted explicit restriction would retain exactly the same history and writer, crossing the archived instruction and a directive that all offered alternatives meet the restriction, with ordinary resampling in both arms. A genuine soft preference in a shared decision supplies the counterexample to hardening. Require accurate final alternatives and role-stratified Match as separate readouts. Earlier global promotion of B is already contradicted on the larger multi-preference roster. This case motivates a controlled comparison; it supplies no evidence yet for a runtime rule that can reliably identify the eligible cases.

[Source and original checks](run_bridge.py) · [Endpoint ceiling and comparator scores](PRIOR_ROUTER_READOUT.md) · [Reproducible new join](route_body_audit.py) · [Aggregate counts](ROUTE_BODY_AUDIT.json)
