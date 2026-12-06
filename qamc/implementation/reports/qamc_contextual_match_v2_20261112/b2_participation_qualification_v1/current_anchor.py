"""Rebind the two-writer opportunity count to the corrected development anchor."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())


def analyze(root, project=None):
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    writers = read(root / "b2_packet_writer_cross_v1_deployment/private/SETTLED.json")["scores"]
    refs = read(HERE.parent / "b2_same_task_delivery_v1/PAIRED_ROWS.json")
    corrected = read(HERE.parent / "b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
    by_input = defaultdict(list)
    for row in corrected:
        by_input[row["task"], row["task_history"]].append(row)
    families, histories, result = {}, {}, {}
    empty_rows = read(HERE.parent / "b2_packet_writer_cross_v1/GROUNDED_LEAGUE_ROWS.json")
    for uid, ref, extra in zip(sorted(writers), refs, empty_rows, strict=True):
        c = cards[uid]
        family = families.setdefault(json.dumps(c["task"], sort_keys=True), len(families)+1)
        history = histories.setdefault(json.dumps([c["task"], c["sources"]], sort_keys=True), len(histories)+1)
        n = c["positions"]
        assert (family, history, n, c["stratum"]) == (ref["family"], ref["input_group"], ref["positions"], ref["stratum"])
        matches = [r for r in by_input[family, history] if r["positions"] == n and r["stratum"] == c["stratum"]
                   and r["scores"]["rp"] == ref["scores"]["RPR_PAPER_FULL"]
                   and r["scores"]["memadapter"] == ref["scores"]["RELEASED_MEMADAPTER"]]
        assert matches
        options = {tuple(r["scores"]["old"]) for r in matches}
        anchor = list(options.pop()) if len(options) == 1 else [None, None]
        row = {"anchor": anchor, "rp": ref["scores"]["RPR_PAPER_FULL"], "adapter": ref["scores"]["RELEASED_MEMADAPTER"]}
        row.update(empty=extra["query_only"], diet=ref["scores"]["DIET_COUNT"])
        for m in ("base", "candidate"):
            row[m] = [v["matched"] if (v := writers[uid][m].get(t)) is not None else None
                      for t in ("DetailedJudge", "Figure14Judge")]
        assert row["base"] == ref["scores"]["CONSENSUS_EMPTY_NATIVE"]
        result[uid] = {m: None if None in x else x == [n,n] for m,x in row.items()}

    gaps = []
    outside = []
    league = 0
    complete = 0
    for u in result:
        for v in result:
            if (cards[u]["stratum"] != "all_A" or cards[v]["stratum"] == "all_A" or
                    cards[u]["task"] != cards[v]["task"] or cards[u]["sources"] == cards[v]["sources"]):
                continue
            if all(result[x][m] is not None for x in (u,v) for m in ("base","empty","rp","diet","adapter")):
                league += 1
                if all(result[x]["diet"] for x in (u,v)) and not all(
                        result[x]["base"] or result[x]["empty"] for x in (u,v)):
                    outside.append((u,v))
            l, r = [[result[x][m] for m in ("base","candidate")] for x in (u,v)]
            if None in l+r:
                continue
            complete += 1
            if any(l) and not any(r):
                gaps.append((u,v))
    assert (complete,len(gaps)) == (111,46)
    reference = read(HERE.parent / "b2_decision_need_v1/FOLLOWUP_RESULTS.json")["secondary_league"]
    assert (league, len(outside), len({cards[u]["group"] for u,v in outside})) == (
        reference["pairs"],reference["diet_success_outside_ceiling"],reference["groups_with_diet_success_outside_ceiling"])
    targets = sorted({v for _,v in gaps})
    if project is not None:
        return project(targets, result, cards, refs, by_input)
    outcomes = Counter(f"{result[u]['anchor']}/{result[v]['anchor']}" for u,v in gaps)
    outside_outcomes = Counter(f"{result[u]['anchor']}/{result[v]['anchor']}" for u,v in outside)
    return dict(outside_old_endpoint_ceiling=len(outside), outside_common_pairs=league,
                outside_also_in_writer_gaps=len(set(gaps).intersection(outside)), outside_current_anchor=outside_outcomes,
                old_complete_pairs=complete,old_gap_pairs=len(gaps),corrected_anchor_pair_outcomes=outcomes,
                unique_applicable_inputs=len(targets),applicable_source_groups=len({cards[v]["group"] for v in targets}),
                applicable_by_stratum=dict(Counter(cards[v]["stratum"] for v in targets)),
                applicable_joint_perfect={m:dict(Counter(str(result[v][m]) for v in targets)) for m in ("anchor","rp","adapter")},
                applicable_external_perfect_with_nonperfect_anchor=sum(result[v]["anchor"] is False and
                      any(result[v][m] is True for m in ("rp","adapter")) for v in targets))


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2,sort_keys=True))
