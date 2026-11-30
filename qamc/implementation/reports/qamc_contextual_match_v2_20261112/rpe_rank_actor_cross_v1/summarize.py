"""Aggregate frozen final answers and show all-assignment missingness bounds."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
TRACKS = ("DetailedJudge", "Figure14Judge")
ARMS = ("QQ", "QK", "KQ", "KK")
PAIRS = (("KQ", "QQ"), ("KK", "QK"), ("QK", "QQ"), ("KK", "KQ"), ("KK", "QQ"))
METRICS = {"DetailedJudge": ("OPB", "UPB", "FM"),
           "Figure14Judge": ("FB", "UPB", "RII", "LF", "VG", "Judge")}


def read(path):
    return json.loads(path.read_bytes())


def score(row, arm, track):
    grade = row["archive"][track] if arm == "archive" else row["arms"][arm]["scores"][track]
    if not grade or grade["status"] != "OK":
        return None
    size = row["positions"]
    if track == "DetailedJudge":
        match = grade.get("match")
        if not match or match["positions"] != size:
            return None
        n = match["matched"]
        values = grade
    else:
        if grade["positions"] != size:
            return None
        n = grade["matched"]
        values = grade["severity"]
    if type(n) is not int or n < 0 or n > size:
        return None
    metrics = {k: values[k] for k in METRICS[track] if type(values.get(k)) in (int, float)}
    return {"matched": n, "exact": n == size, "metrics": metrics}


def grade_status(row, arm, track):
    grade = row["arms"][arm]["scores"][track]
    if grade is None:
        return "UNSCORED"
    if grade["status"] == "OK" and score(row, arm, track) is None:
        return "MATCH_UNUSABLE"
    return grade["status"]


def total(rows, track):
    result = {arm: {"match": 0, "exact": 0, "severity": Counter(), "severity_tasks": Counter()} for arm in ARMS}
    common = [r for r in rows if all(score(r, arm, track) is not None for arm in ARMS)]
    for row in common:
        for arm in ARMS:
            val = score(row, arm, track)
            out = result[arm]
            out["match"] += val["matched"]
            out["exact"] += val["exact"]
            out["severity"].update(val["metrics"])
            out["severity_tasks"].update(val["metrics"].keys())
    return {"tasks": len(common), "positions": sum(r["positions"] for r in common),
            "source_groups": len({r["group"] for r in common}), "arms": result}


def pair(rows, track, candidate, baseline):
    counts = Counter({"tasks": 0, "positions": 0, "candidate_match": 0, "baseline_match": 0})
    group_effect = defaultdict(int)
    severity = {k: Counter(tasks=0, candidate=0, baseline=0) for k in METRICS[track]}
    lower, upper = 0, 0
    for row in rows:
        new, old = (score(row, arm, track) for arm in (candidate, baseline))
        if new is not None and old is not None:
            a, b = new["matched"], old["matched"]
            counts.update(tasks=1, positions=row["positions"], candidate_match=a, baseline_match=b,
                          candidate_exact=new["exact"], baseline_exact=old["exact"])
            for k in new["metrics"].keys() & old["metrics"].keys():
                severity[k].update(tasks=1, candidate=new["metrics"][k], baseline=old["metrics"][k])
            group_effect[row["group"]] += a - b
            lower += a - b
            upper += a - b
        elif new is not None:
            lower += new["matched"] - row["positions"]
            upper += new["matched"]
        elif old is not None:
            lower -= old["matched"]
            upper += row["positions"] - old["matched"]
        else:
            lower -= row["positions"]
            upper += row["positions"]
    signs = Counter("win" if v > 0 else "loss" if v < 0 else "tie" for v in group_effect.values())
    return dict(counts, missing_bounds=[lower, upper], groups=signs, severity=severity)


def structural(rows):
    out = Counter({"tasks": len(rows), "valid_both_estimation": 0})
    for r in rows:
        a, b = (r["estimation"][arm] for arm in ("Q", "K"))
        out["archived_open"] += r["old_open"]
        out.update({f"q_{a['status']}": 1, f"k_{b['status']}": 1})
        for arm, info in (("q", a), ("k", b)):
            if info["status"] == "OK":
                out[f"{arm}_normalized_replies"] += sum(info["normalized"])
        if any(info["status"] != "OK" for info in (a, b)):
            continue
        if len(a["policy"]) != r["positions"] or len(b["policy"]) != r["positions"]:
            raise ValueError("Policy does not cover every frozen position")
        paired = tuple(zip(a["policy"], b["policy"]))
        out.update(valid_both_estimation=1,
                   changed_policy_positions=sum(x != y for x, y in paired),
                   changed_policy_tasks=a["policy"] != b["policy"],
                   actual_wire_diff_on_fixed_qwen=(r["arms"]["QQ"]["wire"] != r["arms"]["KQ"]["wire"]))
        from_mode, to_mode = ("on" if info["opened"] else "off" for info in (a, b))
        out[f"{from_mode}_to_{to_mode}"] += 1
        for x, y in paired:
            out[f"policy_{x}_to_{y}"] += 1
    return out


def build(rows):
    result = {}
    for scope in ("ALL", "A", "B", "C"):
        selected = [r for r in rows if scope == "ALL" or r["stratum"] == scope]
        scores = {}
        for track in TRACKS:
            common = total(selected, track)
            matches = {arm: cell["match"] for arm, cell in common["arms"].items()}
            interaction = matches["KK"] - matches["QK"] - matches["KQ"] + matches["QQ"]
            scores[track] = {
                "common": common, "additive_difference_in_differences": interaction,
                "paired": {new + "_vs_" + old: pair(selected, track, new, old) for new, old in PAIRS},
                "historical_figure17_reference": pair(selected, track, "QQ", "archive"),
                "status": {arm: Counter(grade_status(r, arm, track) for r in selected)
                    for arm in ARMS},
            }
        result[scope] = {"mechanics": structural(selected), "scores": scores}
    return result


def rank_gate_counts(rows):
    """Join top-C calls to exposed author labels in the evaluation process."""
    from qamc.common import parse_object

    cases = read(RUN / "private" / "FROZEN.json")["cards"]
    common = {r["uid"] for r in rows if all(v["status"] == "OK" for v in r["estimation"].values())}
    gold = {}
    for uid in common:
        card = cases[uid]
        if card["case"]["independent_confirmation"] is not False:
            raise ValueError("The gate audit is limited to exposed development data")
        record = read(HERE.parents[2] / card["case"]["evaluation_path"])
        intent = record["intent_type"]
        if len(intent) != card["positions"]:
            raise ValueError("Exposed author label count differs from the frozen contract")
        gold[uid] = dict(enumerate(intent))
    audit = {"common_author_labels": Counter(v for labels in gold.values() for v in labels.values())}
    for code in ("Q", "K"):
        first_c = Counter()
        visible = RUN / (code + "RPR_IPE") / "visible"
        used = set()
        for file in visible.glob("*/record.json"):
            uid = read(file)["unit"]["root_id"]
            if uid in gold:
                if uid in used:
                    raise ValueError("Repeated IPE receipt for a frozen task")
                used.add(uid)
                raw = read(file.with_name("response.json"))["answer"]
                ranks = parse_object(raw)["rankings"]
                for rank in ranks:
                    order = "".join("".join(rank["order"]).split()).upper()
                    if order[0] == "C":
                        first_c[gold[uid][int(rank["memory_id"][1:])]] += 1
        if used != common:
            raise ValueError("An accepted IPE receipt is missing from the exposed audit")
        audit[code + "_ipe_top_c_author_labels"] = first_c
    return audit


def main():
    settled = RUN / "private" / "SETTLED.json"
    stage = {}
    for folder in sorted(RUN.iterdir()):
        receipts = [read(f) for f in folder.glob("visible/*/record.json")]
        if receipts:
            usage = [(r.get("usage") or {}).get("total_tokens") for r in receipts]
            elapsed = [r["elapsed_seconds"] for r in receipts
                       if type(r.get("elapsed_seconds")) in (int, float)]
            stage[folder.name] = {"physical": len(receipts),
                                  "statuses": Counter(r["status"] for r in receipts),
                                  "tokens": sum(n for n in usage if n is not None),
                                  "unknown_usage": usage.count(None),
                                  "retries": sum(r.get("automatic_retries", 0) for r in receipts),
                                  "requests_with_elapsed_time": len(elapsed),
                                  "median_elapsed_seconds": round(median(elapsed), 3) if elapsed else None}
    out = {"stages": stage, "settled": settled.exists()}
    if settled.exists():
        settlement = read(settled)
        rows = settlement["rows"]
        out["panels"] = build(rows)
        out["offline_rank_gate_audit"] = rank_gate_counts(rows)
        out["all_arms_both_tracks"] = {
            t: total([r for r in rows if all(score(r, a, u) is not None for a in ARMS for u in TRACKS)], t)
            for t in TRACKS
        }
        out["scoring_receipts_reused"] = {
            t: len(read(RUN / "private" / f"{t}_ARCHIVE.json"))
            for t in TRACKS
        }
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
