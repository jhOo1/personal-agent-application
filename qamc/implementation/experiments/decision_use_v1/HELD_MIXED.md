# Frozen mixed-history check

Three independent GPT-6.3-astra sessions each authored 24 Chinese open
requests in separate domains without seeing the paper, policies, benchmark,
outputs or scores. Each author supplied two topically related records to omit,
one helpful preference and one decisive preference per question. These are
intended roles for synthetic diagnostics. They are separate from RPEval labels.

Use all 72 questions once with all four records in a fixed random order.
Apply the existing overlap screen to requests and records before any calls.
The roster including record order, task, prompts for direct writing, references
and method names hashes to
22e8aca4f3515f69773fb72777f1c0cbb62b414e045549aec74ee49fdec53174.
No tuning, excluding hard cases or changing labels after generation.

Use the existing Qwen whole-system implementation, RP-Reasoner, and the
same direct Qwen writer under two conditions, empty and full. Each judge
(Qwen and GLM independently) grades every distinct output with the existing
multi-record rubric. The primary contrast is whole-answer success for QAMC
minus the union of the two direct answers per question. Count wins and
losses as well as passes. Separately report the comparison with RP-Reasoner.
Resample all four outputs together by question for 10,000 paired bootstrap
draws. Report both judges whatever the direction of either comparison.
