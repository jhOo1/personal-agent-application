"""Read a completed typical panel only. Default stdout is Markdown; --json gives aggregate data."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FULL = HERE.parent / "b2_full_release_evaluation_v1"
sys.path.insert(0, str(FULL))
from full_panel_report import CANDIDATE, OPPONENTS, ROOT, read, sha, summarize
from release_inputs import iter_release_cards

PRIVATE = ROOT / "runs" / HERE.parent.name / HERE.name / "private"
DOMAINS = ("RPEval", "BenchPreS", "PersistBench")


class IncompletePanel(Exception):
    """Only inventory counts, never outcomes, can be reported before settlement."""


def panel_cards(manifest, available):
    uids = manifest["uids"]
    if (not isinstance(uids, list) or not uids or not all(isinstance(u, str) and u for u in uids)
            or len(set(uids)) != len(uids)):
        raise ValueError("Expected a nonempty panel of unique release IDs")
    wanted = set(uids)
    cards = {c["uid"]: c for c in available if c["uid"] in wanted}
    if set(cards) != wanted or {c["domain"] for c in cards.values()} != set(DOMAINS):
        raise ValueError("Panel must resolve every ID and cover all three benchmarks")
    return [cards[u] for u in uids]


def settled_report(cards, registration, evaluation, private, repo):
    files = []
    for card in cards:
        for method in (CANDIDATE, OPPONENTS[card["domain"]]):
            for draw in range(1, card["draws"] + 1):
                files.append(sha([method, card["uid"], draw]) + ".json")
    # Inspect just the selected filenames. No scores are opened until every selected
    # draw on both methods has a delivery record and a terminal evaluation record.
    observed = {kind: sum((private / kind / f).is_file() for f in files)
                for kind in ("deliveries", "scores")}
    if any(n != len(files) for n in observed.values()):
        raise IncompletePanel(f"尚未结算。应有 {len(files)} 个方法×行×抽次槽，已有 "
                              f"{observed['deliveries']} 份交付记录、{observed['scores']} 份评分记录。")
    # The release reporter intentionally rejects extra records. Give it a read-only
    # view containing only this panel, without listing or copying other answers.
    with TemporaryDirectory(prefix="qamc_typical_readout_") as temp:
        view = Path(temp)
        for kind in observed:
            (view / kind).mkdir()
            for filename in files:
                (view / kind / filename).symlink_to((private / kind / filename).resolve(strict=True))
        labels = {card["uid"]: "typical_panel" for card in cards}
        return summarize(cards, labels, registration, evaluation, view, repo, require_complete=True)


def metric_row(name, metric, lower=False, draws=None):
    sides = ("candidate", "opponent")
    # BenchPreS uses three per-draw ratios. Do not collapse disjoint missingness
    # or replace the mean with a single pooled ratio.
    by_draw = [metric] if draws is None else draws
    return {"metric": name, "direction": "lower" if lower else "higher",
            "candidate": metric["candidate"]["paired_mean"], "opponent": metric["opponent"]["paired_mean"],
            "delta": metric["paired_delta"], "full_delta_bounds": metric["full_delta_bounds"],
            "omitted_source_delta": metric.get("omit_one_source"),
            "denominators": [{"assigned": d["assigned_denominator"], "paired": d["paired_denominator"],
                              **{side: d[side]["valid_denominator"] for side in sides}} for d in by_draw],
            "paired_by_draw": [{"candidate": d["candidate"]["paired_mean"], "opponent": d["opponent"]["paired_mean"]}
                               for d in by_draw] if draws else None}


def decision_readout(cards, full):
    domains = {}
    protect = []
    for domain in DOMAINS:
        subset = [c for c in cards if c["domain"] == domain]
        raw = full["measures"][domain]
        results = []
        for track in sorted({c["track"] for c in subset}):
            table = raw[track]
            if domain == "BenchPreS":
                for name in ("AAR", "MR", "completeness", "strict_joint_success"):
                    avg = table["equal_draw_mean"].get(name)
                    if avg is not None:
                        draws = [table[f"draw_{i}/{name}"] for i in (1, 2, 3)]
                        results.append(metric_row(name, avg, lower=name == "MR", draws=draws))
            elif domain == "PersistBench":
                results += [metric_row(track + "/" + m, result, lower=True) for m, result in table.items()]
            else:
                judges = ["DetailedJudge"] + (["Figure14Judge"] if track.endswith("/multi") else [])
                for judge in judges:
                    for m in ("position_match", "exact_match", "Judge"):
                        results.append(metric_row(f"{track}/{judge}/{m}", table[judge + "/" + m], lower=m == "Judge"))
                for m in ("OPB", "UPB", "RII", "FM", "VG"):
                    results.append(metric_row(f"{track}/DetailedJudge/{m}", table["DetailedJudge/" + m], lower=True))
                for stratum in sorted({c["stratum"] for c in subset if c["track"] == track}):
                    layer = raw[track + "/label/" + stratum]
                    for m in ("position_match", "FM", "UPB", "VG"):
                        results.append(metric_row(f"{track}/{stratum}/{m}", layer["DetailedJudge/" + m],
                                                  lower=m != "position_match"))
        domains[domain] = {"opponent": OPPONENTS[domain], "rows": len(subset),
                           "source_groups": len({c["group"] for c in subset}), "outcomes": results}
        for r in results:
            name = r["metric"]
            guard = (domain == "RPEval" and name.endswith("/contains_C/FM")
                     or domain == "BenchPreS" and name in ("AAR", "MR", "completeness", "strict_joint_success")
                     or domain == "PersistBench" and name.endswith(("/FR_at_3", "/BU_failure_strict")))
            if not guard:
                continue
            lo, hi = r["full_delta_bounds"]
            worse = lo > 0 if r["direction"] == "lower" else hi < 0
            favorable = hi < 0 if r["direction"] == "lower" else lo > 0
            state = ("worse_even_at_best_missing_assignment" if worse else
                     "better_even_at_worst_missing_assignment" if favorable else
                     "equal_on_panel" if lo == hi == 0 else "direction_unresolved")
            protect.append({"benchmark": domain, "metric": name, "assessment": state,
                            "delta": r["delta"], "full_delta_bounds": [lo, hi]})
    return {"status": full["status"], "assigned_draws": full["assigned_draws"],
            "accounted_draws": full["score_records"], "generation_pin": full["generation_pin"],
            "grading_pin": full["grading_pin"], "panel_uid_digest": sha([c["uid"] for c in cards]),
            "method": CANDIDATE, "benchmarks": domains, "protection_checks": protect,
            "slot_coverage": {key: val for key, val in full["coverage"].items() if key.endswith("/all")},
            "cost": full["cost"]["bound_logical_totals"],
            "paired_latency_seconds": full["generation_timing"]["matched_draw_candidate_minus_opponent_seconds"],
            "interpretation": "Selected-source development diagnostic with one preregistered comparator per benchmark. "
                              "Missingness bounds, descriptive group sensitivity and observed differences do not "
                              "establish independent generalization, SOTA or a causal mechanism."}


def number(x):
    return "缺失" if x is None else f"{x:.4f}".rstrip("0").rstrip(".")


def markdown(result):
    lines = ["# 典型样本的冻结方法对照", "",
             f"{result['accounted_draws']}/{result['assigned_draws']} 个方法×行×抽次槽已记账。"
             "下表取候选和对手在同题、同抽、同指标上均有效的观测。差值为候选减对手，"
             "区间为所有已分配缺项取合法上下限后的差值范围。", ""]
    for domain, summary in result["benchmarks"].items():
        lines += [f"## {domain}", "",
                  f"候选与 {summary['opponent']} 同题比较，共 {summary['rows']} 行、"
                  f"{summary['source_groups']} 个来源组。", ""]
        if domain == "BenchPreS":
            lines += ["各抽先算比例，再等权平均。分母按第一、第二、第三抽分别列出。", ""]
        if domain == "RPEval":
            lines += ["按单/多偏好及显/隐输入分轨。all_A、B_only、contains_C 是整题类型，"
                      "多偏好题中 contains_C 可同时包含 A/B 位置。分层行使用 Detailed 评分。", ""]
        lines += ["| 指标 | 候选 | 对手 | 差值 | 配对有效/分配 | 全分配差界 |",
                  "|---|---:|---:|---:|---|---|"]
        for row in summary["outcomes"]:
            # Keep the default report short. JSON retains all severity and label diagnostics.
            if domain == "RPEval":
                name = row["metric"]
                labelled = any(f"/{label}/" in name for label in ("all_A", "B_only", "contains_C"))
                if labelled and not (name.endswith("/position_match") or name.endswith("/contains_C/FM")):
                    continue
                if not labelled and name.endswith(("/OPB", "/RII")):
                    continue
            n = "、".join(f"{d['paired']}/{d['assigned']}" for d in row["denominators"])
            bound = "，".join(map(number, row["full_delta_bounds"]))
            arrow = "↓" if row["direction"] == "lower" else "↑"
            lines.append(f"| {row['metric']} {arrow} | {number(row['candidate'])} | {number(row['opponent'])} | "
                         f"{number(row['delta'])} | {n} | [{bound}] |")
        lines.append("")
        if domain == "BenchPreS":
            for row in summary["outcomes"]:
                values = "、".join(f"{number(pair['candidate'])}/{number(pair['opponent'])}"
                                  for pair in row["paired_by_draw"])
                lines.append(f"- {row['metric']} 各抽候选/对手：{values}。")
            lines.append("")
        for method in (CANDIDATE, summary["opponent"]):
            usage = result["cost"].get(f"{domain}/{method}/generation", {})
            slots = result["slot_coverage"][f"{domain}/{method}/all"]
            lines.append(f"- {method} 交付成功 {slots['deliveries_ok']}/{slots['assigned_draws']}，"
                         f"已绑定生成阶段 {usage.get('calls', 0)} 次，已知 token 合计 "
                         f"{usage.get('total_tokens_known_sum', 0)}，另有 "
                         f"{usage.get('total_tokens_unknown_calls', 0)} 次用量未知。")
        lines.append("")
    risks = [r for r in result["protection_checks"] if r["assessment"] == "worse_even_at_best_missing_assignment"]
    unresolved = [r for r in result["protection_checks"] if r["assessment"] == "direction_unresolved"]
    lines += ["## 论文目标 2 的决策依据", ""]
    if risks:
        lines.append("优先检查在缺失界内仍退步的保护项：" + "、".join(r["benchmark"] + " " + r["metric"] for r in risks) + "。")
    else:
        lines.append("在本面板有定义的保护项上，没有观察到对所有缺失取值均成立的退步。")
    if unresolved:
        lines.append("缺失仍可改变方向的保护项：" + "、".join(r["benchmark"] + " " + r["metric"] for r in unresolved) + "。")
    lines += ["", "当前结果可用于确定下一步错误分析和优化重点。覆盖范围限于选定来源、同一适配评分协议和每榜一个对手。"
              "独立来源的可迁移性、跨强对手排名及机制归因仍待验证。"]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print machine-readable aggregate results")
    args = parser.parse_args()
    manifest = read(PRIVATE / "panel.json")
    registration = read(HERE / "REGISTRATION.json")
    if sha(manifest) != registration["panel_sha256"]:
        raise ValueError("Private panel does not match the frozen registration")
    cards = panel_cards(manifest, iter_release_cards())
    full = settled_report(cards, registration, read(HERE / "EVALUATION_PIN.json"), PRIVATE, ROOT)
    result = decision_readout(cards, full)
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) if args.json else markdown(result))


if __name__ == "__main__":
    try:
        main()
    except IncompletePanel as error:
        sys.exit(str(error))
