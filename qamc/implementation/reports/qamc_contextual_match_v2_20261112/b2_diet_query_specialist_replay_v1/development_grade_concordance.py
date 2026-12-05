"""Paired signs under two Detailed graders and Qwen Figure14, on fixed deliveries."""
import json
from collections import Counter, defaultdict
from runpy import run_path

from released_rubric_anchor import HERE, ROOT, RUN, read


def sign(delta):
    return "win" if delta > 0 else "loss" if delta < 0 else "tie"


def compare():
    parse = run_path(str(HERE.parent / "b2_rpe_author_aggregate_v1/replay.py"))["author_parser"]()
    cohort = read(RUN / "private/SETTLED.json")["Detailed"]
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    rows = read(HERE / "QWEN_WRITER_CORRECTION.json")["rows"]
    index = {(r["task"], r["task_history"]): r for r in rows}
    families, histories = {}, {}
    report = defaultdict(Counter)
    found = set()
    for uid, card in sorted(cards.items()):
        if card["domain"] != "RPEval":
            continue
        task = json.dumps(card["task"], sort_keys=True)
        history = json.dumps([card["task"], card["sources"]], sort_keys=True)
        f = families.setdefault(task, len(families) + 1)
        h = histories.setdefault(history, len(histories) + 1)
        if uid not in cohort:
            continue
        found.add(uid)
        row = index[f, h]
        assert (row["positions"], row["stratum"]) == (card["positions"], card["stratum"])
        counts = report[row["stratum"]]
        counts["assigned"] += 1
        cells = cohort[uid]
        assert all(cells[a]["status"] == "OK" for a in ("anchor", "rp"))
        g = [tuple(map(int, parse(cells[a]["answer"])["match"].split("/"))) for a in ("anchor", "rp")]
        if any(m != card["positions"] for _, m in g):
            counts["gpt_denominator_mismatch"] += 1
            continue
        q, r = (row["scores"][a] for a in ("old", "rp"))
        if None in q + r:
            counts["missing_qwen_grade"] += 1
            continue
        differences = (g[0][0] - g[1][0], q[0] - r[0], q[1] - r[1])
        counts["paired"] += 1
        counts["/".join(map(sign, differences))] += 1
        if all(v < 0 for v in differences):
            counts["all_loss"] += 1
    assert found == set(cohort)
    return report


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True))
