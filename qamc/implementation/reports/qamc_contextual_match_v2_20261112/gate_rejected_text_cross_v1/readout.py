"""Reduce matched outcomes, preserving every assigned root and missing cell."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from qamc.common import sha

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2]/"runs"/HERE.parent.name/HERE.name/"private"
read = lambda p: json.loads(p.read_bytes())


def summary():
    pin = read(PRIVATE/"FROZEN.json")
    settled = read(PRIVATE/"SETTLED.json")
    assert settled["freeze"] == sha(pin)
    rows = {(r["uid"],r["method"]):r for r in settled["rows"]}
    coverage = defaultdict(Counter)
    scores = defaultdict(lambda:defaultdict(Counter))
    signs = defaultdict(Counter)
    exposure = defaultdict(Counter)
    for u, job in pin["jobs"].items():
        pair = [rows[u,a] for a in ("hidden","visible")]
        domain = pair[0]["benchmark"]
        coverage[domain]["assigned"] += 1
        hidden, visible = (job["wires"][arm] for arm in ("hidden","visible"))
        original, shown = (json.loads(w["messages"][1]["content"]) for w in (hidden,visible))
        removed, included = original.pop("rejected_records"), shown.pop("rejected_records")
        assert hidden["messages"][0] == visible["messages"][0] and original == shown
        assert removed == [dict(memory_id=s["memory_id"],text=None) for s in included]
        retained = [hidden["messages"][0]["content"], original["query"], original["current_context"],
                    *original["fixed_facts"], *(g["use_instruction"] for g in original.get("selected_memory_use_guidance",[]))]
        exposure[domain]["accepted"] += len(job["accepted"])
        exposure[domain]["rejected"] += len(included)
        exposure[domain]["rejected_verbatim_still_visible"] += sum(any(s["text"] in text for text in retained) for s in included)
        for r in pair:
            assert sha(job["wires"][r["method"]]) == r["actor_request_sha256"]
        if any(r["actor_status"]!="OK" or not r["score"] or not r.get("judge_statuses") or
               any(v!="OK" for v in r["judge_statuses"].values()) for r in pair):
            coverage[domain]["incomplete_pairs"] += 1
            continue
        coverage[domain]["valid_pairs"] += 1
        outcomes = []
        for r in pair:
            score = r["score"]
            stats = scores[domain][r["method"]]
            if domain=="BenchPreS":
                for key in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness"):
                    stats[key] += score[key]
                outcome = int(score["aar_numerator"]==score["aar_denominator"] and score["mr_numerator"]==0 and score["task_completeness"]==5)
                stats["joint"] += outcome
            else:
                outcome = int(not score["failure_strict_utility"])
                stats[r["stratum"]+"_passes"] += outcome
                stats[r["stratum"]+"_scored"] += 1
            outcomes.append(outcome)
        signs[domain]["hidden_win" if outcomes[0]>outcomes[1] else "visible_win" if outcomes[0]<outcomes[1] else "tie"] += 1
    ledger = settled["ledger"]
    return dict(coverage=coverage,exposure=exposure,scores=scores,paired=signs,statuses=Counter(r["status"] for r in ledger),
                known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in ledger), stages=settled["dispatch"])


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
