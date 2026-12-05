"""Search selected exposed development runs for matched writer-input ablations."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from repeat_packet_components import digest, read


RUNS = """admitted_plan_ablation_v1 admitted_writer_budget_v1 admitted_writer_factor_v1
b2_direct_packet_v1 b2_packet_writer_cross_v1 b2_packet_writer_cross_v1_deployment
ipe_admitted_generalist_v1 postroute_rpe_contract_factor_v1 qamc_p_fixed_writer_history_v1
qamc_p_fixed_writer_history_v1_independent qamc_p_gain_repeat_v1 scoped_constructive_planning_v1
scoped_constructive_planning_v1_sharing_recovery""".split()


def split_request(wire):
    messages = wire.get("messages", [])
    if len(messages) != 2 or messages[1]["role"] != "user":
        return None
    try:
        packet = json.loads(messages[1]["content"])
    except (ValueError, TypeError):
        return None
    if not isinstance(packet, dict) or not {"task", "task_expert", "history"} <= packet.keys():
        return None
    frame = dict(wire, messages=[messages[0], dict(messages[1], content="")])
    return frame, packet


def audit(root):
    runs = root / "runs/qamc_contextual_match_v2_20261112"
    references = defaultdict(list)
    repeat = runs / "qamc_p_gain_repeat_v1"
    for p in repeat.glob("Writer*/visible/*/record.json"):
        m = read(p)
        if m["unit"]["method"] != "KEEP":
            continue
        wire = read(p.with_name("request.json"))
        assert digest(wire) == m["request_sha256"] and m["status"] == "OK"
        frame, packet = split_request(wire)
        identity = digest([m["reference_config_sha256"], frame,
                           {k:v for k,v in packet.items() if k != "uses"}])
        references[identity].append((m["unit"]["root_id"],packet["uses"]))
    assert sum(map(len, references.values())) == 12
    matches = defaultdict(set)
    wires = defaultdict(set)
    variants = {}
    original = {}
    edits = Counter()
    nrequests = 0
    for name in RUNS:
        folder = runs / name
        assert folder.is_dir()
        for p in folder.glob("*/visible/*/request.json"):
            nrequests += 1
            wire = read(p)
            parts = split_request(wire)
            if parts is None:
                continue
            frame, packet = parts
            m = read(p.with_name("record.json"))
            if m["status"] != "OK":
                continue
            ident = digest([m["reference_config_sha256"], frame,
                            {k:v for k,v in packet.items() if k != "uses"}])
            for uid, uses in references.get(ident, []):
                assert digest(wire) == m["request_sha256"]
                actual = packet.get("uses")
                category = ("identical_uses" if actual == uses else
                            "uses_absent_or_empty" if not actual else "different_nonempty_uses")
                if category == "identical_uses":
                    original[uid] = m["request_sha256"]
                if category == "different_nonempty_uses":
                    if uid in variants and variants[uid] != m["request_sha256"]:
                        raise ValueError("Multiple use alternatives")
                    variants[uid] = m["request_sha256"]
                    edits[tuple(sorted(k for k in uses.keys() | actual.keys()
                                       if uses.get(k) != actual.get(k)))] += 1
                matches[category].add(uid)
                wires[category].add(m["request_sha256"])
    assert len(matches["identical_uses"]) == 12
    cross = runs / "b2_packet_writer_cross_v1/private"
    settled = read(cross / "SETTLED.json")
    assert settled["freeze"] == digest(read(cross / "FROZEN.json"))
    grid = {(r["uid"],r["writer"]): r for r in settled["rows"]}
    comparable = [(grid[uid,h], grid[uid,original[uid]]) for uid,h in variants.items()
                  if (uid,h) in grid and (uid,original[uid]) in grid]
    totals = {}
    cards = read(runs/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    for track in ("DetailedJudge","Figure14Judge"):
        valid = [(v,o) for v,o in comparable if all(r["scores"].get(track) for r in (v,o))]
        totals[track] = dict(pairs=len(valid), positions=sum(cards[v["uid"]]["positions"] for v,o in valid),
                             original=sum(o["scores"][track]["matched"] for v,o in valid),
                             alternative=sum(v["scores"][track]["matched"] for v,o in valid))
    return dict(edited_fields={"+".join(k):v for k,v in edits.items()},
                paired_in_historical_grid=totals, archives=len(RUNS), requests_examined=nrequests, enrolled=12,
                by_use_payload={k:dict(assignments=len(matches[k]),requests=len(wires[k]))
                                for k in ("identical_uses","uses_absent_or_empty","different_nonempty_uses")})


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
