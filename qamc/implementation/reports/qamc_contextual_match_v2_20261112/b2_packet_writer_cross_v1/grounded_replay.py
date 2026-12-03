"""Replay the deployed writer rule on development receipts, without dispatch."""
from collections import Counter
import json
from full_development_cross import HERE, ROOT, RUN, PR, READ, REG, PIN, trace, sha, stage_receipt
from grounded_compact import generate_grounded

pin = READ(PIN)
settled = READ(PR / "SETTLED.json")
assert sha(pin) == settled["freeze"] == READ(REG)["freeze"]
cards = READ(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
cache = READ(ROOT / "b2_full_release_evaluation_v1/private/candidate_cache.json")
assert sha(cache) == READ(HERE.parent / "b2_full_release_evaluation_v1/REGISTRATION.json")["development_cache"]
altered = {u: h for u, _, h in pin["grid"]}
selected = set()
coverage = Counter()
for u, c in cards.items():
    def request(stage, wire):
        path = trace.REPO / cache[u]["draws"]["1"][stage]
        original = READ(path.with_name("request.json"))
        if original != wire:
            assert stage == "Writer" and u in altered and sha(wire) == altered[u]
            digest = altered[u]
            path = (trace.REPO / pin["refs"][digest] if digest in pin["refs"] else
                    trace.stage_file(RUN, "Writer", u, "DEPLOY", digest))
            selected.add(u)
        state, answer = stage_receipt(stage, path, wire, pin["service"], cards)
        return {"status": state, "answer": answer}
    result = generate_grounded(c["task"], c["sources"], request)
    coverage[c["domain"]] += 1
    if u in selected or u not in altered:
        assert result["status"] == settled["statuses"][u]
assert all(cards[u]["domain"] == "RPEval" for u in selected)
tracks = trace.TRACKS
arms = ("base", "candidate", "grounded")
scores = settled["scores"]
for u, s in scores.items():
    s["grounded"] = s["candidate" if u in selected else "base"]
common = [u for u,s in scores.items() if all(s[a].get(t) for a in arms for t in tracks)]
def exact(u, arm):
    return all(scores[u][arm][t]["exact"] for t in tracks)
pairs = [(i,p) for i in common if cards[i]["stratum"] == "all_A" for p in common
         if cards[p]["stratum"] != "all_A" and cards[i]["task"] == cards[p]["task"]
         and cards[i]["sources"] != cards[p]["sources"]]
out = {"entry_checks": coverage, "eligible_compact": len(altered), "selected": len(selected),
       "selected_by_stratum": Counter(cards[u]["stratum"] for u in selected),
       "common_tasks":len(common), "positions":sum(cards[u]["positions"] for u in common),
       "pairs":Counter(cards[p]["stratum"] for _,p in pairs), "scores":{}}
for arm in arms:
    joint = Counter(cards[p]["stratum"] for i,p in pairs if exact(i, arm) and exact(p, arm))
    out["scores"][arm] = {"match":[sum(scores[u][arm][t]["matched"] for u in common) for t in tracks],
                          "joint":joint}
    severity = {}
    for track in tracks:
        for metric in ("OPB", "UPB", "FM", "LF"):
            valid = [u for u in common if all(metric in scores[u][a][track]["metrics"] for a in arms)]
            if valid:
                severity[f"{track}/{metric}"] = [sum(scores[u][arm][track]["metrics"][metric] for u in valid), len(valid)]
    out["scores"][arm]["severity_sum_n"] = severity
def joint_delta(i, p):
    return int(exact(i,"grounded") and exact(p,"grounded")) - int(exact(i,"base") and exact(p,"base"))
groups = {cards[u]["group"] for pair in pairs for u in pair}
leave_out = [sum(joint_delta(i,p) for i,p in pairs if group not in (cards[i]["group"],cards[p]["group"])) for group in groups]
out["paired_changes_vs_base"] = Counter(joint_delta(i,p) for i,p in pairs)
out["omit_one_source_net"] = [min(leave_out), max(leave_out)]
print(json.dumps(out, indent=2))
