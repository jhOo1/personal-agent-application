"""Describe existing empty packets, fixed-output contrasts and potential exact reuse."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median

from open_contract import (ROOT, READ, sha, archived_rows, writer_inventory, prepare_writer,
                           revise, change_wire, contracts, make_row, grade_jobs)
from receipts import history, receipt
from score_replay import scored_cell, TRACKS
from archive import find_draws, first
from open_league import fixed_panel

HERE = Path(__file__).resolve().parent
PARENT = ROOT / "b2_open_writer_contract_v1" / "private"


def main():
    plan = READ(PARENT / "TRIAL_FROZEN.json")
    result = READ(PARENT / "SETTLED.json")
    if result["freeze"] != sha(plan):
        raise ValueError("Bad source snapshot")
    closed_plan = READ(ROOT / "b2_closed_writer_regression_v1/private/TRIAL_FROZEN.json")
    old = archived_rows()
    original = writer_inventory(old, plan["service"])
    compact_rows = {r["uid"]:r for r in result["rows"] if r["method"] == "COMPACT"}
    _, fixed, scores = fixed_panel()
    specialist = READ(ROOT / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    jobs = {}
    task_hashes = defaultdict(set)
    empty = {}
    by_bench = defaultdict(Counter)
    for uid, c in plan["cards"].items():
        row = compact_rows[uid]
        if row["visible_ids"] or c["active"]:
            continue
        w, pkt, _ = prepare_writer(original[old[uid]["actor_request_sha256"]], "MASK")
        revised = revise(pkt)
        if revised is not pkt:
            w = change_wire(w, revised)
        w = closed_plan["cards"][uid].get("off", w)
        packet = json.loads(w["messages"][1]["content"])
        if sha(w) != c["ordinary_sha"] or packet["history"] != []:
            raise ValueError("Evidence-bearing or different ordinary request")
        empty[uid] = w
        task_hashes[c["domain"]].add(sha(packet["task"]))
        by_bench[c["domain"]]["empty_tasks"] += 1
        for arm, wire in contracts(w).items():
            if arm in ("SHORT", "COMPACT"):
                jobs[uid,arm] = wire
    archive = find_draws(jobs, plan["service"], empty, HERE.name)
    cached_answers = []
    for (uid,arm), wire in jobs.items():
        h = first(archive, uid, wire)
        if h is not None:
            by_bench[plan["cards"][uid]["domain"]][arm + "_" + h["state"]] += 1
            card = plan["cards"][uid]
            card = {**card, "packet": json.loads(wire["messages"][1]["content"])}
            cached_answers.append(make_row(card, arm, receipt(h["path"], wire, plan["service"]), wire))

    class ArchivedOnly:
        def stage(self, stage, queries, score):
            matches = history(queries, plan["service"], empty, HERE.name)
            return {k: receipt(matches[k], wire, plan["service"]) if k in matches else
                    {"status": "NO_ARCHIVED_GRADE", "answer": None, "request_sha256": sha(wire)}
                    for k, wire in queries.items()}

    grade_jobs(cached_answers, plan["cards"], ArchivedOnly())
    comparable = defaultdict(Counter)
    for row in cached_answers:
        uid = row["uid"]
        c = plan["cards"][uid]
        for track in TRACKS[c["domain"]]:
            base = scored_cell(c, compact_rows[uid], track)
            alt = scored_cell(c, row, track)
            if base is None or alt is None:
                continue
            key = c["domain"] + "/" + track + "/" + row["method"]
            block = comparable[key]
            block["tasks"] += 1
            for name in ("positions", "match", "passed", "completeness", "realized", "misapplied"):
                if name in base:
                    block["incumbent_" + name] += base[name]
                    block["alternative_" + name] += alt[name]

    cohort = [u for u in empty if u in fixed and fixed[u]["stratum"] == "all_A"]
    lengths = []
    deltas = Counter()
    for uid in cohort:
        ref = specialist[uid]
        text = ref["wires"]["NATIVE"]["messages"][1]["content"]
        if ref["history_open"] or "<Personas>\n[]\n<Question>\n" not in text or "<Intents>\nNone\n" not in text:
            raise ValueError("Native reference is not empty")
        query = json.loads(empty[uid]["messages"][1]["content"])["task"]["query"]
        if text.split("<Question>\n", 1)[1].split("\n<Intents>", 1)[0] != query:
            raise ValueError("Different current question")
        lengths.append((len(compact_rows[uid]["answer"]),len(ref["native"]["answer"])))
        for t in ("DetailedJudge","Figure14Judge"):
            deltas[t] += scores[uid]["NATIVE"][t]["matched"] - scores[uid]["DELIVER"][t]["matched"]
    data = {"parent_freeze": result["freeze"], "natural_branches": by_bench,
            "distinct_empty_tasks": {k:len(v) for k,v in task_hashes.items()},
            "same_question_both_empty_all_A": {"tasks": len(cohort), "groups":len({fixed[u]["group"] for u in cohort}),
            "positions":sum(fixed[u]["positions"] for u in cohort), "median_characters_B2_native": list(map(median,zip(*lengths))),
            "native_minus_B2": deltas}, "archived_same_packet_scores": comparable, "new_calls":0}
    print(json.dumps(data,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
