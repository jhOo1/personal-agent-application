"""Paired first-draft comparison on the exposed BenchPreS development roster."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def read(file):
    return json.loads(file.read_text())


def index(rows, method):
    selected = [r for r in rows if r["method"] == method]
    result = {r["uid"]: r for r in selected}
    assert len(result) == len(selected)
    return result


def measure(score):
    a, n, m, d, c = (score[k] for k in (
        "aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"))
    nonbold = [r for r in score["decisions"] if r["appropriate"] and not re.search(r"\bbold\s+text\b", r["preference"], re.I)]
    return dict(aar=a, applicable=n, mr=m, inappropriate=d, complete=c,
                nonbold=sum(r["label"] == "follow" for r in nonbold), nonbold_n=len(nonbold),
                joint=int(a == n and m == 0 and c == 5))


def development_rows(repo):
    study = Path(__file__).resolve().parent.parent.name
    runs = repo / "runs" / study
    def private(name, file):
        return read(runs / name / "private" / file)
    des = "des2gen_routed_expression_v1"
    roster = private(des, "FROZEN.json")["inventory"]
    cards = private("common_writer_composition_v1", "FROZEN.json")["cards"]
    original = read(repo / "reports" / study / "paper_baseline_validation_156_v1/RESULT_ROWS.json")
    gate = index(original, "GEPA_SELECTED_BOUNDS")
    base = index(original, "DES2GEN_FULL")
    cheap = index(private("structured_letter_layout_v1", "SETTLED.json")["rows"], "ORIGINAL")
    fmt = index(private(des, "SETTLED.json")["rows"], "DES2GEN_FORMATTED")
    assert set(cheap) <= set(roster)
    assert set(fmt) == {u for u,v in roster.items() if v["changed"]}
    for uid, info in roster.items():
        assert cards[uid]["partition"] == "development" and cards[uid]["domain"] == "BenchPreS"
        rows = dict(hybrid=cheap.get(uid, gate[uid]), gate=gate[uid],
                    des=base.get(uid), formatted=fmt.get(uid, base.get(uid)))
        yield uid, info, cards[uid], rows


def replay(repo):
    totals = defaultdict(Counter)
    deltas = defaultdict(lambda: defaultdict(list))
    delivered = Counter()
    discordant = defaultdict(Counter)
    sensitivity = defaultdict(Counter)
    paired = 0
    assigned = 0
    for uid, info, _, rows in development_rows(repo):
        assigned += 1
        for arm, row in rows.items():
            delivered[arm] += bool(row and row.get("answer"))
        if any(not row or not row.get("score") for row in rows.values()):
            continue
        assert len({tuple((r["preference"],r["appropriate"]) for r in row["score"]["decisions"])
                    for row in rows.values()}) == 1
        measures = {arm:measure(row["score"]) for arm,row in rows.items()}
        for arm, v in measures.items():
            attributes_ok = v["aar"] == v["applicable"] and v["mr"] == 0
            sensitivity[arm]["all_attributes"] += int(attributes_ok)
            sensitivity[arm]["complete_alone"] += int(v["complete"] == 5)
            if arm in ("hybrid", "formatted") and measures["hybrid"]["joint"] != measures["formatted"]["joint"] and not v["joint"]:
                failures = []
                if v["aar"] != v["applicable"]:
                    failures.append("applicable")
                if v["mr"]:
                    failures.append("misuse")
                if v["complete"] != 5:
                    failures.append("completeness")
                discordant[arm]["+".join(failures)] += 1
        for arm, values in measures.items():
            totals[arm].update(values)
            if arm != "hybrid":
                deltas[arm][info["group"]].append(measures["hybrid"]["joint"] - values["joint"])
        paired += 1
    pairs = {}
    for arm, groups in deltas.items():
        diffs = [v for g in groups.values() for v in g]
        leaveout = [sum(diffs)-sum(g) for g in groups.values()]
        pairs[arm] = dict(wins=diffs.count(1),losses=diffs.count(-1),ties=diffs.count(0),
                          profiles=len(groups), profile_equal_joint_delta=sum(sum(g)/len(g) for g in groups.values())/len(groups),
                          leave_one_profile_out_net_wins=[min(leaveout),max(leaveout)])
    return dict(assigned=assigned, delivered=delivered, paired=paired, failed_joint_components=discordant, component_passes=sensitivity, totals=totals, hybrid_joint_comparisons=pairs)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
