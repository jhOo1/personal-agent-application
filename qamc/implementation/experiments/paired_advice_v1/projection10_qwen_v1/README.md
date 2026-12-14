# Grading archived answers for source withdrawal

[Results and paired counts](RESULTS.md) cover two questions about the same 47 mixed explicit RPEval profiles. The first concerns the ten profiles where the deployed policy narrowed its proposal. The second concerns all 47 profiles under the controlled writer.

## Evidence

* [Original withdrawal ledger](../projection10.json) supplies the anonymous order, archived joint scores, suitability and binary use.
* [Qwen](projection.json) and [GLM](projection_glm.json) follow that same order. In each row the entries give matched positions and an exact-answer flag. The arms are the unprojected proposal (`double`), reduced records with the original uses (`restored`), and jointly reduced records and uses (`writer`). None of these three conditions removes the entire set of instructions by construction.
* [Severity](severity.json) follows the same order. Each clarification identifies the grader, one-based profile number and arm. It fills the sole missing overall rating. The five diagnostic fields and role scores remain the original grades.
* [Binary follow-up](binary_glm.json) stores only the additional whole-profile flags and the corresponding output caps. The two original GLM judgments remain missing in the frozen ledger.
* [Separate GLM supplement](records_glm.json) preserves the invalid first judgment on the Records arm of [the three-condition comparison](../../records47_v1/RESULTS.md). In this study, Records removes every use instruction while preserving the selected source texts.

## Verification

Run `python -B check.py` from this directory with Python 3.11 or newer. The standard-library check uses the small ledgers here, the original withdrawal ledger and the [47-profile scores](../../records47_v1/grades.json). It reconstructs both components of accuracy, paired changes, exact two-sided McNemar probabilities and the separate diagnostic endpoints. Each contrast is paired by profile. Position comparisons count how many profiles gain or lose correct positions.

The following private checks additionally require the two pinned archives, the original Records journal and the supplemental journals in a common folder outside the repository. They access no service. Replace `PRIVATE` with that folder.

```sh
python -X utf8 -B supplement.py PRIVATE --export
python -X utf8 -B supplement.py PRIVATE --glm --export
python -X utf8 -B judge_field.py PRIVATE --export
```

The private checks verify the frozen acquisition paths, the three terminal requests per changed profile, each original answer fingerprint and each graded response. The task, task-only plan, message template, source order and writer settings agree within each triple. Response matching uses the exact original request, including the model and generation settings.

The collector requires an explicit `--live` flag for network access. It checks existing receipts, reserves one private file per new request before dispatch and declines to reissue pending or completed requests. The four collection stages were the initial Qwen controls and GLM Records supplement, the GLM controls and two binary judgments (`--glm`), the three failed transmissions or deliveries (`--glm --recover`), and the missing overall scores together with the one length recovery (`judge_field.py --extend`). The last two stages require the corresponding failed receipts. Raw text and service receipts stay outside version control.

## Collection accounting

The journals record 58 physical grading attempts and 54 valid results. These comprise 40 Figure 14 control grades, one Records grade, two binary judgments and 11 Judge clarifications. There were no new writing calls. Four attempts failed before recovery, one each through a timeout, an HTTP 503, a length stop and an HTTP 200 without usable final text. No rate-limit response occurred.

The three slots served 20, 19 and 19 requests. Peak overlap was 21 overall and seven on any one slot. The busiest 60 seconds included 21 valid completions. These small, separately dispatched batches do not measure sustained capacity.
