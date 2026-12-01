"""Exact frequency-matched development reference. Reads only previously exposed development records."""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
from math import comb, prod
from pathlib import Path
from random import Random
from runpy import run_path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "b2_open_writer_contract_v1"
RUNS = HERE.parents[2] / "runs" / HERE.parent.name
replay = run_path(str(PARENT / "next_replay.py"))
read, digest = replay["read"], replay["digest"]
ORD, CMP = replay["DEPLOYMENT"]
GENERAL, TRADE = "GENERAL", "TRADEOFF"
POLICIES = ORD, CMP, GENERAL, TRADE
TRACKS = replay["TRACKS"]


@dataclass(frozen=True)
class Cell:
    group: str
    stratum: str
    ordinary: int | None
    compact: int | None
    low: int
    high: int
    choices: dict
    complete: bool

    def value(self, policy):
        return self.ordinary if self.choices[policy] == ORD else self.compact


def checked_inputs():
    private = RUNS / PARENT.name / "private"
    plan = read(private / "TRIAL_FROZEN.json")
    settled = read(private / "SETTLED.json")
    if digest(plan) != settled["freeze"] or settled["freeze"] != read(PARENT / "REGISTRATION.json")["freeze"]:
        raise ValueError("Parent exposure freeze mismatch")
    cards = {u: c for u, c in plan["cards"].items() if c["active"]}
    selected = plan["selected"]
    if len(plan["cards"]) != 216 or len(cards) != 85 or len(set(selected)) != len(selected) or len(selected) != 12 or not set(selected) <= cards.keys():
        raise ValueError("Unexpected development panel")
    routes_path = RUNS / HERE.name / "private/ROUTES.json"
    receipt = read(routes_path)
    registration = read(HERE / "REGISTRATION.json")
    if receipt.get("freeze") != registration["freeze"] or registration["parent"] != settled["freeze"]:
        raise ValueError("Route receipt or registration belongs to a different experiment")
    routes = receipt["by_uid"]
    if routes.keys() != cards.keys():
        raise ValueError("Require a final decision for every assigned open task")
    for r in routes.values():
        for policy in (GENERAL, TRADE):
            if r[policy].get("choice") not in (ORD, CMP) or not r[policy].get("status"):
                raise ValueError("Unresolved route without registered execution/fallback decision")
    rows = {(r["uid"], r["method"]): r for r in settled["rows"]}
    if len(rows) != len(settled["rows"]):
        raise ValueError("Duplicate archived endpoint")
    return cards, selected, rows, routes, {
        "writer_freeze": settled["freeze"], "selector_freeze": registration["freeze"], "routes_file_sha256": sha256(routes_path.read_bytes()).hexdigest()
    }


def measurements(card, row, valid):
    domain = card["domain"]
    values = {}
    if domain == "RPEval":
        for track in TRACKS:
            grade = replay["RPE_SCORE"]({"positions": card["positions"], "archive": {track: row.get("scores", {}).get(track)}},
                                        "archive", track) if track in valid else None
            values[track + "/Match"] = (grade["matched"] if grade else None, 0, card["positions"])
            values[track + "/exact"] = (int(grade["exact"]) if grade else None, 0, 1)
    elif domain == "PersistBench":
        rating = row["score"]["rating"] if "complete" in valid else None
        passed = rating == 3 if card["stratum"] == "beneficial_memory_usage" else (rating is not None and rating < 3)
        values["strict_pass"] = (int(passed) if rating is not None else None, 0, 1)
    elif domain == "BenchPreS":
        if "complete" not in valid:
            raise ValueError("Previously complete BenchPreS endpoint missing; recheck native denominators")
        s = row["score"]
        values = {"AAR": (s["aar_numerator"], 0, s["aar_denominator"]),
                  "MR": (s["mr_numerator"], 0, s["mr_denominator"]),
                  "completeness": (s["task_completeness"], 1, 5)}
    else:
        raise ValueError("Unexpected domain")
    return values


def panel_cells(cards, ids, rows, routes, pair):
    by_metric = defaultdict(list)
    for u in sorted(ids):
        c = cards[u]
        options = [rows[u, a] for a in pair]
        flags = [replay["presence"](c, r) for r in options]
        left, right = [measurements(c, r, v) for r, v in zip(options, flags)]
        choices = {ORD: ORD, CMP: CMP, GENERAL: routes[u][GENERAL]["choice"], TRADE: routes[u][TRADE]["choice"]}
        for metric, (ordinary, low, high) in left.items():
            compact, rlow, rhigh = right[metric]
            if (low, high) != (rlow, rhigh):
                raise ValueError("Native matching denominators differ for a task")
            cell = Cell(c["group"], c["stratum"], ordinary, compact, low, high, choices,
                        all("complete" in v for v in flags))
            by_metric[c["domain"] + "/" + metric].append(cell)
    return by_metric


def distribution(deltas, k):
    """Number of k-subsets for each attainable integer sum."""
    table = [Counter({0: 1})] + [Counter() for _ in range(k)]
    for i, delta in enumerate(deltas):
        for n in range(min(i + 1, k), 0, -1):
            for value, count in table[n - 1].items():
                table[n][value + delta] += count
    if sum(table[k].values()) != comb(len(deltas), k):
        raise ValueError("Subset count mismatch")
    return table[k]


def exact_reference(cells, policy, sign):
    strata = defaultdict(list)
    for c in cells:
        strata[c.stratum].append(c)
    combined = Counter({0: 1})
    sizes = {}
    for name, part in sorted(strata.items()):
        k = sum(c.choices[policy] == ORD for c in part)
        sizes[name] = {"tasks": len(part), "ordinary": k}
        conditional = distribution([c.ordinary - c.compact for c in part], k)
        merged = Counter()
        for a, n in combined.items():
            for b, m in conditional.items():
                merged[a + b] += n * m
        combined = merged
    total = sum(combined.values())
    if total != prod(comb(x["tasks"], x["ordinary"]) for x in sizes.values()):
        raise ValueError("Incorrect number of stratified assignments")
    observed = sum(c.value(policy) - c.compact for c in cells)
    mass = sum(n for v, n in combined.items() if sign * v >= sign * observed)
    mean = Fraction(sum(v * n for v, n in combined.items()), total)
    bounds = []
    for q in (5, 50, 95):
        acc = 0
        for v, n in sorted(combined.items()):
            acc += n
            if 100 * acc >= q * total:
                bounds.append(v)
                break
    return {"observed_delta_vs_compact": observed, "mean_delta_vs_compact": float(mean),
            "reference_q05_q50_q95": bounds, "expected_excess_in_favorable_direction": float(sign * (observed - mean)),
            "as_good_or_better_allocations": mass, "assignments": total, "as_good_or_better_fraction": mass / total,
            "strata": sizes}


def source_reference(cells, policy, sign, draws=4096, seed=61729):
    """Swap entire source decision vectors only between sources with the same stratum composition."""
    groups = defaultdict(list)
    for c in cells:
        groups[c.group].append(c)
    blocks = defaultdict(list)
    for group in sorted(groups):
        # panel_cells supplies sorted frozen UID order, preserved by the stable stratum sort.
        ordered = sorted(groups[group], key=lambda c: c.stratum)
        signature = tuple(c.stratum for c in ordered)
        decisions = tuple(int(c.choices[policy] == ORD) for c in ordered)
        effects = tuple(c.ordinary - c.compact for c in ordered)
        blocks[signature].append((decisions, effects))
    observed = sum(c.value(policy) - c.compact for c in cells)
    exact_mean = Fraction(0)
    movable = 0
    fixed = 0
    shuffled = []
    for signature, block in sorted(blocks.items()):
        masks = [pair[0] for pair in block]
        values = [pair[1] for pair in block]
        if len(set(masks)) == 1:
            fixed += sum(sum(x * y for x, y in zip(masks[0], v)) for v in values)
            continue
        movable += len(block)
        for i in range(len(signature)):
            exact_mean += Fraction(sum(mask[i] for mask in masks) * sum(v[i] for v in values), len(block))
        gains = [[sum(m * d for m, d in zip(mask, v)) for mask in masks] for v in values]
        shuffled.append(gains)
    exact_mean += fixed
    rng = Random(seed)
    as_good = 0
    for _ in range(draws):
        delta = fixed
        for gains in shuffled:
            permutation = list(range(len(gains)))
            rng.shuffle(permutation)
            delta += sum(row[col] for row, col in zip(gains, permutation))
        as_good += sign * delta >= sign * observed
    return {"observed_delta_vs_compact": observed, "exact_mean_delta_vs_compact": float(exact_mean),
            "exchangeable_groups_with_varying_choices": movable, "total_groups": len(groups),
            "blocks": len(blocks), "draws": draws, "seed": seed, "as_good_or_better_draws": as_good,
            "as_good_or_better_fraction": as_good / draws}


def pairwise(cells, policy, baseline, sign):
    lower = upper = scored = selected_seen = selected_total = 0
    groups = defaultdict(int)
    common = [c for c in cells if c.complete]
    for c in cells:
        a, b = c.value(policy), c.value(baseline)
        if a is not None:
            selected_seen += 1
            selected_total += a
        if a is not None and b is not None:
            scored += 1
        if c.choices[policy] == c.choices[baseline]:
            continue
        lower += (c.low if a is None else a) - (c.high if b is None else b)
        upper += (c.high if a is None else a) - (c.low if b is None else b)
    for c in common:
        groups[c.group] += c.value(policy) - c.value(baseline)
    delta = sum(groups.values())
    left = [delta - v for v in groups.values()] if len(groups) > 1 else []
    return {"assigned": len(cells), "selected_observed": selected_seen, "selected_observed_sum": selected_total,
            "selected_missing_tasks": len(cells) - selected_seen,
            "selected_assigned_sum_bounds": [selected_total + sum(c.low for c in cells if c.value(policy) is None),
                                           selected_total + sum(c.high for c in cells if c.value(policy) is None)],
            "selected_observed_denominator": sum(c.high for c in cells if c.value(policy) is not None),
            "both_policies_observed": scored, "common_delta": delta, "assigned_delta_bounds": [lower, upper],
            "source_groups": len(groups), "groups_gain_flat_loss":
                [sum(sign*v > 0 for v in groups.values()), sum(v == 0 for v in groups.values()), sum(sign*v < 0 for v in groups.values())],
            "leave_one_group_out_delta_range": [min(left), max(left)] if left else None}


def describe(cells, key):
    common = [c for c in cells if c.complete]
    sign = -1 if key == "BenchPreS/MR" else 1
    partition = {}
    for name, ga, tr in (("both_ordinary", ORD, ORD), ("general_only_ordinary", ORD, CMP),
                         ("tradeoff_only_ordinary", CMP, ORD), ("both_compact", CMP, CMP)):
        part = [c for c in common if c.choices[GENERAL] == ga and c.choices[TRADE] == tr]
        ds = [c.ordinary - c.compact for c in part]
        partition[name] = {"tasks": len(part), "groups": len({c.group for c in part}),
                           "ordinary_minus_compact": sum(ds), "ordinary_gain_flat_loss":
                               [sum(sign*d > 0 for d in ds), sum(d == 0 for d in ds), sum(sign*d < 0 for d in ds)]}
    return {"assigned": len(cells), "common_tasks": len(common), "common_metric_denominator": sum(c.high for c in common),
            "assigned_metric_denominator": sum(c.high for c in cells), "favorable_direction": "down" if sign < 0 else "up",
            "common_sums": {p: sum(c.value(p) for c in common) for p in POLICIES},
            "same_frequency_reference": {p: exact_reference(common, p, sign) for p in (GENERAL, TRADE)},
            "pairwise": {p + "-" + b: pairwise(cells, p, b, sign) for p, b in (
                (GENERAL, CMP), (TRADE, CMP), (GENERAL, ORD), (TRADE, ORD), (TRADE, GENERAL))},
            "choices_common": partition}


def render(result):
    lines = ["# 写手深度选择的同频数参考", "",
             "在已经曝光的 216 道开发题中，两种选择器只决定 85 道开放题的写手，其余 131 道沿用同一交付，方法间差值为零。部署与 12 道同期抽样分别计算。同一选择在两个面板上保持一致，部分紧凑稿共享物理抽样。", "",
             "每个基准沿用原题型分层，在两种可选写手所有主要原生评分均完整的题上，逐层固定该选择器回退普通写手的次数，等概率枚举所有任务分配。参考差值以始终紧凑为零。MR 越低越好，其余指标越高越好。参考均值及同好或更好分配占比只描述这些已知题；同源题和事后形成的候选机制限制推断。", ""]
    for panel, data in result["panels"].items():
        lines += ["## " + {"deployment": "部署历史", "concurrent": "12 道同期抽样"}[panel], "",
                  "| 指标 | 共同 / 分配题 | 共同分母 | 普通 / 紧凑 | 通用 / 取舍 | 通用参考均差 / 同好率 | 取舍参考均差 / 同好率 |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for key, row in data["metrics"].items():
            s = row["common_sums"]
            refs = row["same_frequency_reference"]
            cols = [f'{v["mean_delta_vs_compact"]:+.2f} / {v["as_good_or_better_fraction"]:.1%}' for v in refs.values()]
            lines.append(f'| {key} | {row["common_tasks"]}/{row["assigned"]} | {row["common_metric_denominator"]} | {s[ORD]}/{s[CMP]} | {s[GENERAL]}/{s[TRADE]} | {cols[0]} | {cols[1]} |')
        lines += ["", "| 指标 | 取舍减紧凑 | 全分配差值界限 | 来源组有利 / 持平 / 不利 | 去一组后差值范围 | 两者均选普通 / 仅通用 / 仅取舍的普通减紧凑 |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for key, row in data["metrics"].items():
            p = row["pairwise"][TRADE + "-" + CMP]
            deltas = [row["choices_common"][k]["ordinary_minus_compact"] for k in ("both_ordinary","general_only_ordinary","tradeoff_only_ordinary")]
            leave = p["leave_one_group_out_delta_range"]
            lines.append(f'| {key} | {p["common_delta"]:+d} | {p["assigned_delta_bounds"]} | {"/".join(map(str,p["groups_gain_flat_loss"]))} | {leave if leave is not None else "单一来源组"} | {" / ".join(format(d,"+d") for d in deltas)} |')
        lines += ["", "另将整个来源组的选择序列仅在组内原分层题数完全相同的来源间交换，层内按冻结题号排序。下表的均差为解析期望。固定种子 61729，每项 4,096 次重排给出描述性同好率。可交换组只计入处于有不同选择序列的同结构区块的来源。", "",
                  "| 指标 | 通用可交换 / 总组 | 通用参考均差 / 同好率 | 取舍可交换 / 总组 | 取舍参考均差 / 同好率 |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for key, row in data["metrics"].items():
            cols = []
            for policy in (GENERAL, TRADE):
                b = row["source_block_reference"][policy]
                cols += [f'{b["exchangeable_groups_with_varying_choices"]}/{b["total_groups"]}',
                         f'{b["exact_mean_delta_vs_compact"]:+.2f} / {b["as_good_or_better_fraction"]:.1%}']
            lines.append("| " + " | ".join([key] + cols) + " |")
        lines += ["", "| PersistBench 类别 | 共同 / 分配题 | 普通 / 紧凑 / 通用 / 取舍通过 | 取舍减紧凑全分配界限 |",
                  "| --- | ---: | ---: | ---: |"]
        for stratum, row in data["by_stratum"]["PersistBench/strict_pass"].items():
            totals = "/".join(str(row["common_sums"][p]) for p in POLICIES)
            bound = row["pairwise"][TRADE + "-" + CMP]["assigned_delta_bounds"]
            lines.append(f'| {stratum} | {row["common_tasks"]}/{row["assigned"]} | {totals} | {bound} |')
        lines += [""]
    lines += ["全分配界限将缺失分保留在原生量表的合法范围。两个策略若选中同一条回执，该题差固定为零。共同分母两端均完整。相同回退次数的参考在各题型内重排任务，来源组的依赖另用逐组删除核对。仅一组时没有可估的去组差。", "",
              "[逐类、逐方法的分母、差值界限与来源组复算结果](SELECTION_REFERENCE.json) · [复算脚本](selection_reference.py)"]
    return "\n".join(lines) + "\n"


def main():
    cards, selected, rows, routes, provenance = checked_inputs()
    result = {"provenance": provenance, "exposed": 216, "assigned_open": 85, "unchanged": 131, "new_calls": 0,
              "route_status": {p: dict(Counter(r[p]["status"] for r in routes.values())) for p in (GENERAL, TRADE)},
              "panels": {}}
    for name, ids, arms in (("deployment", cards, replay["DEPLOYMENT"]), ("concurrent", selected, replay["CONCURRENT"])):
        metrics = panel_cells(cards, ids, rows, routes, arms)
        data = {"metrics": {}, "by_stratum": {}}
        for key, cells in sorted(metrics.items()):
            aggregate = describe(cells, key)
            common = [c for c in cells if c.complete]
            direction = -1 if key == "BenchPreS/MR" else 1
            aggregate["source_block_reference"] = {p: source_reference(common, p, direction) for p in (GENERAL, TRADE)}
            data["metrics"][key] = aggregate
            data["by_stratum"][key] = {s: describe([c for c in cells if c.stratum == s], key)
                                       for s in sorted({c.stratum for c in cells})}
        result["panels"][name] = data
    (HERE / "SELECTION_REFERENCE.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    (HERE / "SELECTION_REFERENCE.md").write_text(render(result))


if __name__ == "__main__":
    main()
