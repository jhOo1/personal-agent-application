# Behavioral check on archived constraint worksheets

Apply the existing strict worksheet criteria to the frozen 37-task open-history comparison before inspecting its paired grades. The prior answer-blind worksheets cover 10 of the 37 tasks. After applying the existing source-and-task scope exclusions, 8 conditions over 6 tasks remain. The other 31 tasks remain in the benchmark score tables. No Actor or judge request was made to establish the subset. Scope SHA-256 `e8de6eb5829e85c42cebab76bd2ba6342d332faaabc4785b426721b401d09b28`.

Once both Actor contracts settle, `pro_condition_review.py packet` recreates the evaluation inputs from fixed manifests. It validates exact source quotes and archived answer hashes, then places the anonymized complete answers, current task and fixed conditions in a private packet. The method key stays in a separate private file. The packet contains no grader results or policy predictions. The worksheet may contain author-C-eligible diagnostic conditions. Those conditions never enter an Actor request.

Apply the existing `SATISFIED`, `VIOLATED`, `OMITTED`, or `UNKNOWN` definitions. Check all endorsed relevant options, including fallback and later recommendations. An explicitly rejected option does not count as an endorsed action. A general statement of compliance alone is insufficient. Mark actual task delivery separately. Record a literal answer witness for each satisfied or violated verdict. Count an absent answer as missing and report paired coverage. The archived worksheet is a small diagnostic subset based partly on model extraction and prior local review. Any new local text inspection is diagnostic and does not substitute for independent human evaluation or either benchmark scoring track.

Run with `PYTHONPATH=src python reports/qamc_contextual_match_v2_20261112/rpe_strategy_search_v1/pro_condition_review.py freeze` in the original checkout root. Use `packet` only once `DeepSeekProOpen/private/SETTLED.json` exists. Both modes are local. The review artifacts stay under `runs/`.

[Worksheet scope and known limitations](CONDITION_READOUT.md) · [Frozen Pro comparison](DEEPSEEK_PRO_OPEN.md) · [Packet builder](pro_condition_review.py)
