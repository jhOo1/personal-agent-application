"""Export sufficient statistics from the historical 151-row development whitelist."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from qamc.common import sha

RUN = ROOT / "runs" / HERE.parent.name
MAIN = RUN / "b2_full_release_evaluation_v1/private"
SUPPLEMENT = RUN / "b2_full_release_memadapter_v1/private"
CANDIDATE = "CONSENSUS_EMPTY_NATIVE"
RP = "RPR_PAPER_FULL"
MEM = "RELEASED_MEMADAPTER"
TRACKS = ("DetailedJudge", "Figure14Judge")


def read(path):
    return json.loads(path.read_bytes())


def local_scores(arm, uid, card, registration, candidate=None):
    name = sha([CANDIDATE, uid, 1]) + ".json"
    folder = MAIN if arm == CANDIDATE else SUPPLEMENT
    score, delivery = (read(folder / k / name) for k in ("scores", "deliveries"))
    assert score["uid"] == delivery["uid"] == uid and score["delivery_sha256"] == sha(delivery)
    if arm == CANDIDATE:
        assert score["draw"] == delivery["draw"] == 1 and score["method"] == delivery["method"] == arm
        assert score["pin"] == registration["first_evaluation"]
        assert score["registration"] == delivery["registration"] == registration["first_generation"]
        assert delivery["public_input"] == sha([card["task"], card["sources"]])
    else:
        assert score["candidate_score"] == sha(candidate)
        assert score["arm"] == delivery["arm"] == arm and score["pin"] == delivery["pin"] == sha(registration)
    cells = [(score["scores"] or {}).get(track) or {} for track in TRACKS]
    matches = [cell.get("matched") for cell in cells]
    for cell, matched in zip(cells, matches):
        if matched is not None:
            assert cell["status"] == "OK" and cell["positions"] == card["positions"]
            assert 0 <= matched <= cell["positions"]
    return score, matches


def export():
    pin = read(RUN / "b2_direct_packet_v1/private/FROZEN.json")
    assert sha(pin) == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    dev = {u: c for u, c in pin["cards"].items() if c["domain"] == "RPEval"}
    registration = read(HERE.parent / "b2_full_release_memadapter_v1/REGISTRATION.json")
    roster = read(MAIN / "supplemental_memadapter_receipts.json")
    assert sha(roster) == registration["historical_assignment_index"]
    assert len(roster) == len(dev) == 151 and {r["development_uid"] for r in roster.values()} == dev.keys()
    ref_dir = RUN / "admission_rp_reference_v1/private"
    rp_pin, rp = read(ref_dir / "FROZEN.json"), read(ref_dir / "SETTLED.json")
    assert rp_pin["service"] == pin["service"] and rp_pin["jobs"].keys() == dev.keys()
    assert all(rp[track]["cells"].keys() == dev.keys() for track in TRACKS)
    external = read(HERE.parent / "b2_packet_state_policy_v1/EXTERNAL.json")["RPEval"]["candidate_opponent_pairs"]
    task_source, equivalent = {}, set()
    groups = defaultdict(lambda: defaultdict(Counter))
    seen = defaultdict(Counter)
    for uid, donor in roster.items():
        u = donor["development_uid"]
        card = dev[u]
        n, task, source = card["positions"], card["task"], card["group"]
        assert set(task) == {"query", "current_context", "facts"}
        key = sha(task)
        assert task_source.setdefault(key, source) == source
        equivalent.add((key, sha([task["query"], task["facts"]])))
        a, candidate = local_scores(CANDIDATE, uid, card, registration)
        _, mem = local_scores(MEM, uid, card, registration, a)
        rp_matches = []
        for track in TRACKS:
            record = rp[track]["cells"][u]
            cell = record["match"] if track == "DetailedJudge" else record
            assert record["status"] == "OK" and cell["positions"] == n and 0 <= cell["matched"] <= n
            rp_matches.append(cell["matched"])
        for arm, opponent in ((RP, rp_matches), (MEM, mem)):
            if None in candidate or None in opponent:
                continue
            g = groups[key][arm]
            g["tasks"] += 1
            g["positions"] += n
            for t, left, right in zip(TRACKS, candidate, opponent):
                g[t] += left - right
                seen[arm][t, CANDIDATE] += left
                seen[arm][t, arm] += right
    assert len(equivalent) == len(task_source) == len({v for _, v in equivalent})
    source_ids = {k: i for i, k in enumerate(sorted(set(task_source.values())), 1)}
    names = ("tasks", "positions", *TRACKS)
    rows = []
    for i, key in enumerate(sorted(task_source), 1):
        entry = {"task_group": i, "source_group": source_ids[task_source[key]]}
        for arm in (RP, MEM):
            counts = groups[key][arm]
            assert counts["tasks"] > 0
            entry[arm] = [counts[n] for n in names]
        rows.append(entry)
    for arm in (RP, MEM):
        expected = external[arm]["common_across_tracks"]
        assert sum(r[arm][0] for r in rows) == expected["tasks"]
        assert sum(r[arm][1] for r in rows) == expected["positions"]
        for t in TRACKS:
            for side in (CANDIDATE, arm):
                assert expected["scores"][t][side]["Match"] == [seen[arm][t, side], expected["positions"]]
    return {"columns_per_opponent": ["paired_tasks", "paired_positions", "detailed_match_delta",
                                     "figure14_match_delta"], "groups": rows}


if __name__ == "__main__":
    exported = export()
    # One line per nested group keeps this small enough to inspect as a table.
    print('{"columns_per_opponent": ' + json.dumps(exported["columns_per_opponent"]) + ', "groups": [')
    print(",\n".join(json.dumps(r, separators=(", ", ": ")) for r in exported["groups"]))
    print("]}")
