"""Count exact source delivery and answer-level failures on exposed C-bearing writer inputs."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys
from hashlib import sha256


def read(path):
    return json.loads(path.read_bytes())


def summarize(root):
    main = "qamc_p_fixed_writer_history_v1"
    qwen, gpt = [read(root / run / "private/SETTLED.json") for run in
                 ("qamc_p_fixed_writer_qwen_grading_v1", main + "_independent")]
    cards = read(root / "unified_development_panel_v1/private/FROZEN.json")["cards"]
    packets = {}
    for run in (main, main + "_independent"):
        for path in (root/run).glob("Writer*/visible/*/record.json"):
            rec = read(path)
            uid = rec["unit"]["root_id"]
            if rec["unit"]["method"] != "KEEP":
                continue
            wire = read(path.with_name("request.json"))
            digest = sha256(json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            assert digest == rec["request_sha256"] and uid not in packets
            packets[uid] = json.loads(wire["messages"][1]["content"])

    assert packets.keys() == qwen["writers"].keys() == gpt["writers"].keys()
    counts = Counter()
    cells = defaultdict(Counter)
    for uid, pair in qwen["grades"]["DetailedJudge"].items():
        card = cards[uid]
        assert card["domain"] == "RPEval" and card["partition"] == "development"
        if card["stratum"] != "contains_C":
            continue
        counts["grading_index"] += 1
        if uid not in packets:
            counts["outside_fixed_writer_roster"] += 1
            continue
        counts["writer_roster"] += 1
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        mapping = {s["memory_id"]: (s["text"], label) for s,label in zip(card["sources"],labels,strict=True)}
        history = packets[uid]["history"]
        seen = set()
        for item in history:
            mid = item["memory_id"]
            assert mid not in seen and mapping[mid][0] == item["text"]
            seen.add(mid)
        visible = sum(mapping[mid][1]=="C" for mid in seen)
        available = labels.count("C")
        assert available
        bucket = "all_C_delivered" if visible == available else ("some_C_delivered" if visible else "no_C_delivered")
        cell = cells[bucket]
        cell["tasks"] += 1
        cell["C_available"] += available
        cell["C_delivered"] += visible
        cell["A_delivered"] += sum(mapping[mid][1]=="A" for mid in seen)
        positions = packets[uid].get("uses",{}).get("influence",{}).get("positions",{})
        for mid in seen:
            if mapping[mid][1] == "C":
                cell["visible_C_policy_" + positions.get(mid, "absent")] += 1
        outcomes = []
        bounds = []
        for scores in (qwen,gpt):
            for track in ("DetailedJudge","Figure14Judge"):
                grade = scores["grades"][track].get(uid,{}).get("KEEP",{})
                match = (grade.get("match") or {}) if track == "DetailedJudge" else grade
                if grade.get("status")=="OK" and match.get("positions")==len(labels) and type(match.get("matched")) is int:
                    matched = match["matched"]
                    outcomes.append(matched == len(labels))
                    bounds.append((max(0, available - matched), min(available, len(labels) - matched)))
        if len(outcomes)==4:
            for name,(lo,hi) in zip(("qwen_detailed","qwen_fig14","gpt41_detailed","gpt41_fig14"),bounds,strict=True):
                cell[name + "_C_misses_min"] += lo
                cell[name + "_C_misses_max"] += hi
            cell["C_on_common"] += available
            cell["all_four_force_a_C_miss"] += all(lo > 0 for lo,hi in bounds)
            cell["four_valid"]+=1
            cell["four_below_perfect"]+=not any(outcomes)
            cell["four_perfect"]+=all(outcomes)
        else:
            cell["incomplete"]+=1
    return {"inventory":counts,"by_source_delivery":dict(cells)}


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
