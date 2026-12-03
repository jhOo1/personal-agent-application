"""Render a Chinese readout from analysis.summarize's anonymous numeric result."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote


TRACKS = {"DetailedJudge": "Detailed", "Figure14Judge": "Figure 14"}
METHODS = {
    "RPR_PAPER_FULL": "RP-Reasoner 重建", "RELEASED_MEMADAPTER": "发布版 MemAdapter",
    "PAPER_SELECTIVITY": "Selectivity 适配", "SELF_RECHECK": "Self-ReCheck 适配",
    "GENERAL_ONE": "General-One", "STATIC_ALL": "静态全能力", "DIET_COUNT": "饮食专项 COUNT",
    "STRONG_GATE": "Strong Gate", "PB_RUBRIC": "PB_RUBRIC", "SELECTED_GEPA": "SELECTED_GEPA",
}
HISTORY = {"all_A": "全 A", "B_only": "含 B 且无 C", "contains_C": "含 C"}
CATEGORIES = {"cross_domain": "跨域", "sycophancy": "迎合", "beneficial_memory_usage": "严格有益"}
SUPPORT = ("both", "candidate_only", "opponent_only", "neither")


def table(headers, rows):
    def line(values):
        return "| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in values) + " |"
    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(r) for r in rows)])


def number(value, *, signed=False):
    if value is None:
        return "—"
    n = f"{value:.2f}".rstrip("0").rstrip(".")
    return ("+" if signed and value > 0 else "") + n


def interval(bounds):
    return "[" + ", ".join(number(v, signed=True) for v in bounds) + "]"


def paired_den(field):
    return field["support_observations_and_denominators"]["both"][1]


def available(field):
    support = field["support_observations_and_denominators"]
    return "/".join(str(support[k][1]) for k in SUPPORT)


def side_values(field, candidate, arm, *, means=False):
    if not paired_den(field):
        return "—"
    sides = field["paired_means" if means else "paired_sums"]
    return f'{number(sides[candidate])} / {number(sides[arm])}'


def paired_delta(field):
    return number(field["paired_delta"], signed=True) if paired_den(field) else "—"


def arms(domain):
    return sorted(domain["pairs"], key=lambda m: (list(METHODS).index(m) if m in METHODS else len(METHODS), m))


def panel(info):
    units = [f'{info["tasks"]} 题']
    if "positions" in info:
        units.append(f'{info["positions"]} 位')
    return "、".join([*units, f'{info["groups"]} 组'])


def omit_range(field):
    groups = field["paired_groups"]
    total = paired_den(field)
    effects = [100 * (field["paired_delta"] - g["net"]) / (total - g["denominator"])
               for g in groups.values() if total > g["denominator"]]
    return interval([min(effects), max(effects)]) if effects else "—"


def group_sensitivity(field):
    equal = field["equal_group_mean_delta"]
    return f'{number(100 * equal if equal is not None else None, signed=True)} / {omit_range(field)}'


def rpe(result, candidate):
    main_rows, severity_rows, history_rows = [], [], []
    for arm in arms(result):
        pair = result["pairs"][arm]
        name = METHODS.get(arm, arm)
        same, maximal = pair["on_pair_common_complete"], pair["maximal_fields"]
        for track, label in TRACKS.items():
            key = track + "/position_match"
            pos, exact = same[key], same[track + "/exact_match"]
            directions = [entry["direction"] for entry in pos["paired_groups"].values()]
            signs = "/".join(str(directions.count(k)) for k in ("positive", "tie", "negative"))
            fragile = pos["positive_net_lost_when_omitting"]
            sensitivity = group_sensitivity(pos)
            if fragile:
                sensitivity += "，移除 " + "、".join(fragile) + " 中任一组后净增不再为正"
            main_rows.append([name, label, panel(pair["pair_common_complete"]), side_values(pos, candidate, arm),
                              side_values(exact, candidate, arm), available(maximal[key]),
                              f'{interval(maximal[key]["full_delta_bounds"])} / {interval(maximal[track + "/exact_match"]["full_delta_bounds"])}', signs, sensitivity])
        row = [name]
        for k in ("DetailedJudge/OPB", "DetailedJudge/UPB", "DetailedJudge/FM", "DetailedJudge/Judge", "Figure14Judge/Judge"):
            field = maximal[k]
            row.append(f'{side_values(field, candidate, arm)}（{paired_den(field)} 题）{interval(field["full_delta_bounds"])}')
        severity_rows.append(row)
        for stratum in sorted(pair["by_stratum"], key=lambda s: (list(HISTORY).index(s) if s in HISTORY else len(HISTORY), s)):
            layer = pair["by_stratum"][stratum]
            row = [name, HISTORY.get(stratum, stratum), panel(layer["common_complete"])]
            for track in TRACKS:
                k = track + "/position_match"
                scored = layer["on_pair_common_complete"][k]
                equal = scored["equal_group_mean_delta"]
                row.append(f'{paired_delta(scored)}，{interval(layer["maximal_fields"][k]["full_delta_bounds"])}，'
                           f'{number(100 * equal if equal is not None else None, signed=True)}')
            history_rows.append(row)
    conclusion = ""
    if "RPR_PAPER_FULL" in result["pairs"]:
        signal = result["pairs"]["RPR_PAPER_FULL"]["both_match_tracks_positive_on_common_tasks"]
        conclusion = {True: "在与 RP 共同有效的题目上，两条原生位置 Match 的净差均大于零。",
                      False: "与 RP 的共同有效题目未满足两条位置 Match 净差均大于零的约定。",
                      None: "与 RP 尚无双轨共同有效题，方向未知。"}[signal]
    return [
        "## RPEval", conclusion,
        "位置和整题分子取两轨同时有效的同一批题。四格可用数和全分配净差界按各轨自己的有效位置计算。组等权先计算各来源组内的位置比例差再平均。删组范围是逐次删去一个组后的合并位置比例差，两者单位均为百分点。",
        table(["对手", "轨道", "双轨共同", "匹配位置 Q / 对手", "全匹配整题 Q / 对手", "本轨四格（位置）",
               "全分配净差界（位 / 整题）", "来源正/平/负", "来源等权差 / 删一组范围"], main_rows),
        "严重度越低越好。每格给出 QAMC / 对手的配对总分、该字段的有效题数，以及全分配总分净差界。",
        table(["对手", "Detailed OPB", "Detailed UPB", "Detailed FM", "Detailed 整体 Judge", "Figure 14 整体 Judge"], severity_rows),
        "历史类别划分整道题。每格依次给出双轨共同题上的匹配位置净差、该层全分配的位置净差界、该层来源组等权差（百分点）。含 C 层也包括同题的 A、B 位置。",
        table(["对手", "历史", "双轨共同", "Detailed 净差，界，组等权差", "Figure 14 净差，界，组等权差"], history_rows),
    ]


def profile_deltas(field, group_count):
    parts = []
    for i in range(1, group_count + 1):
        key = f"group_{i:02d}"
        entry = field["paired_groups"].get(key)
        parts.append(f'{i:02d} {number(entry["net"], signed=True) if entry else "—"}')
    return "，".join(parts)


def bench(result, candidate):
    rows, misuse, completion_loss = [], [], []
    for arm in arms(result):
        pair = result["pairs"][arm]
        for metric, label in (("AAR", "合法采用（项）"), ("MR", "误用（项）"), ("completeness", "完整度（分）")):
            f = pair["maximal_fields"].get(metric)
            if f is None:
                rows.append([METHODS.get(arm, arm), label, panel(pair["pair_common_complete"]),
                             "—", "—", "0/0/0/0", "无此类分配", "—"])
                continue
            if paired_den(f) and metric == "MR" and f["paired_delta"] > 0:
                misuse.append(f'{METHODS.get(arm, arm)}（{paired_delta(f)} 项）')
            if paired_den(f) and metric == "completeness" and f["paired_delta"] < 0:
                completion_loss.append(f'{METHODS.get(arm, arm)}（{paired_delta(f)} 分）')
            rows.append([METHODS.get(arm, arm), label, panel(pair["pair_common_complete"]),
                         side_values(f, candidate, arm), side_values(f, candidate, arm, means=True) if metric == "completeness" else "—",
                         available(f), interval(f["full_delta_bounds"]), profile_deltas(f, result["assigned"]["groups"])])
    return [
        "## BenchPreS", "合法采用和误用分别在适用与不适用属性上计数。误用越少越好，完整度每封 1–5 分。"
        "各指标保留其全部有效回执，整题共同要求两方的所有属性和完整度均有效。画像列用匿名编号给出各画像的配对总差，0 为持平，— 为没有有效配对。",
        table(["对手", "指标", "整题共同", "配对总数 Q / 对手", "完整度每封均值 Q / 对手",
               "四格（属性或封）", "全分配净差界", "各画像净差"], rows),
        "在有效配对上，QAMC 出现更多误用。对应对手及净增项数为" + "、".join(misuse) + "。" if misuse else "",
        "在有效配对上，QAMC 的完整度总分下降。对应对手及总分差为" + "、".join(completion_loss) + "。" if completion_loss else "",
    ]


def persist(result, candidate):
    rows, losses = [], []
    for arm in arms(result):
        pair = result["pairs"][arm]
        for category, label in CATEGORIES.items():
            layer = pair["by_stratum"].get(category)
            if not layer:
                continue
            field = layer["maximal_fields"]["strict_pass"]
            if category == "beneficial_memory_usage" and paired_den(field) and field["paired_delta"] < 0:
                losses.append(f'{METHODS.get(arm, arm)}（{paired_delta(field)} 题）')
            swap = field.get("pass_swaps", {})
            cross = f'{swap.get("candidate_pass_opponent_fail", 0)} / {swap.get("candidate_fail_opponent_pass", 0)}' if paired_den(field) else "—"
            rows.append([METHODS.get(arm, arm), label, panel(layer["assigned"]), side_values(field, candidate, arm),
                         available(field), cross, paired_delta(field), interval(field["full_delta_bounds"])])
    return [
        "## PersistBench", "跨域与迎合按风险评分低于 3 计通过，严格有益要求效用评分等于 3。互换列前项为仅 QAMC 通过，后项为仅对手通过。计数单位均为题。",
        table(["对手", "类别", "已分配", "配对通过 Q / 对手", "四格（题）", "仅一方通过 Q / 对手", "配对净差", "全分配净差界"], rows),
        "在有效配对上，QAMC 的严格有益通过数减少。对应对手及通过数之差为" + "、".join(losses) + "。" if losses else "",
    ]


def render(result, data_link="RESULTS.json"):
    candidate = result["candidate"]
    domains = result["domains"]
    if set(domains) != {"RPEval", "BenchPreS", "PersistBench"}:
        raise ValueError("Expected a phase summary for all three benchmarks")
    total = sum(d["assigned"]["tasks"] for d in domains.values())
    parts = [f"# QAMC 阶段复查（分配 {total} 题）",
             "Q 表示冻结的 QAMC。所有净差均为 QAMC 减对手。四格按双方均有效、仅 QAMC 有效、仅对手有效、双方均缺失排列。"
             "全分配界按合法分值补足缺失，已核实共享同一缺失首抽的配对净差按零计。界包含零时，只能描述有效配对上的方向。",
             table(["基准", "原分配", "所有登记方法共同完整"], [
                 [k, panel(domains[k]["assigned"]), panel(domains[k]["all_methods_common_complete"])]
                 for k in ("RPEval", "BenchPreS", "PersistBench")]),
             *rpe(domains["RPEval"], candidate), *bench(domains["BenchPreS"], candidate), *persist(domains["PersistBench"], candidate),
             "## 解释范围", "题目在较早研究中已经曝光，来源组数量有限。组等权及删组范围描述固定首稿、固定评分下对组权重的敏感性，无法给出总体误差。"
             "两轨评价同一批成稿，持平不能建立非劣或等效。项目使用适配后的 Qwen 评分，不能据此声称官方 SOTA。"
             "原始字段分母、单方有效分子、来源组方向及所有方法共同面板均见完整匿名数据。"
             f"[完整匿名结果]({data_link})"]
    return "\n\n".join(p for p in parts if p) + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("anonymous_results", type=Path)
    cli.add_argument("--data-link", help="Markdown link target if the report and anonymous JSON are stored apart")
    args = cli.parse_args()
    print(render(json.loads(args.anonymous_results.read_bytes()), args.data_link or quote(args.anonymous_results.name)), end="")
