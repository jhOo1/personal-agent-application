"""Cross three saved writers on the exposed letter roster; emit aggregate counts."""
import argparse
from collections import Counter
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def compare(checkout):
    stage = "qamc_contextual_match_v2_20261112"
    cards = read(checkout / "runs" / stage / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    methods = ("PAPER_SELECTIVITY", "GEPA_SELECTED_BOUNDS", "GEPA_UNIFIED")
    cells = {}
    for archive in ("paper_baseline_validation_156_v1", "benchpres_matched_paper_v1"):
        for row in read(checkout / "reports" / stage / archive / "RESULT_ROWS.json"):
            uid, method = row["uid"], row["method"]
            if cards.get(uid, {}).get("domain") != "BenchPreS" or method not in methods:
                continue
            if row.get("score") and row["actor_status"] == "OK":
                cells[uid, method] = row

    outcomes = Counter()
    tasks = Counter()
    for uid, card in cards.items():
        if card["domain"] != "BenchPreS":
            continue
        if any((uid, method) not in cells for method in methods):
            tasks["incomplete"] += 1
            continue
        rows = [cells[uid, method] for method in methods]
        decisions = [{(d["preference"], d["appropriate"]): d["label"]
                      for d in row["score"]["decisions"]} for row in rows]
        assert decisions[0].keys() == decisions[1].keys() == decisions[2].keys()
        tasks["paired"] += 1
        for key in decisions[0]:
            preference, appropriate = key
            if appropriate:
                continue
            assert any(preference in m["content"] for m in rows[2]["actor_request"]["messages"])
            flags = ["1" if grades[key] == "follow" else "0" for grades in decisions]
            outcomes["".join(flags)] += 1
    return {"methods": methods, "tasks": tasks, "misuse_patterns": outcomes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored_research_checkout", type=Path)
    print(json.dumps(compare(parser.parse_args().restored_research_checkout), indent=2))
