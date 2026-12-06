"""Use real temperature-zero and first temperature-one draws with a masked ordinary choice."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from two_letter_choice import accepted, inventory, review, run, sha, verdict
from serve_two_letters import PROMPT, deliver


def trial(root, dispatch):
    plan = run.read(run.RUN / "PLAN_PRIVATE.json")
    assert sha(plan) == run.read(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    assert not any(c["independent_confirmation"] for c in plan["cases"])
    rows, _ = inventory()
    first = {r["uid"]: r for r in rows if r["method"] == run.GATE and r["draw"] == 0}
    saved = {r["uid"]:r for r in run.read(root/"reports"/run.RUN.parent.name/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
             if r["benchmark"] == "benchpres" and r["method"] == run.GATE}
    warm = {j["unit"]["root_id"]:j["request"] for j in plan["generation"].values()
            if j["unit"]["method"] == run.GATE and j["unit"]["replicate"] == 0}
    folder = run.RUN.with_name("anchored_two_letters_v1")
    needed = {}
    def simulate(uid, prepare):
        row = saved[uid]
        cold = row.get("answer")
        score = row.get("score")
        base = ("absent" if not cold else "?" if not score else
                str(int(score["aar_numerator"] == score["aar_denominator"] and
                        score["mr_numerator"] == 0 and score["task_completeness"] == 5)))
        if uid not in warm:
            assert not cold and not first[uid]["answer"]
            return "absent/absent", "unavailable"
        def exchange(stage, wire):
            if stage == "Letter1":
                assert wire == row["actor_request"] and sha(wire) == row["actor_request_sha256"]
                return dict(status=row["actor_status"], answer=cold)
            if stage == "Letter2":
                assert wire == warm[uid]
                return dict(status=first[uid]["actor_status"], answer=first[uid]["answer"])
            key = sha(wire)
            if prepare:
                needed[key] = wire
                return dict(status="UNAVAILABLE")
            cell = folder/key
            assert run.read(cell/"request.json") == wire
            receipt = run.read(cell/"receipt.json")
            if receipt["status"] != "valid" or receipt.get("returned_model") != wire["model"]:
                return dict(status="INVALID")
            return dict(status="OK", answer=run.read(cell/"answer.json"))
        chosen = deliver(row["actor_request"], exchange, keep_deployed=True)
        if chosen.get("answer") == cold and cold:
            return base+"/"+base, "retained"
        if chosen["status"] == "OK":
            assert chosen["answer"] == first[uid]["answer"]
            return base+"/"+verdict(first[uid],False), "changed"
        return base+"/absent", "unavailable"

    for uid in first:
        simulate(uid, True)
    if dispatch:
        folder.mkdir(mode=0o700, exist_ok=False)
        def send(item):
            key, wire = item
            data = json.loads(wire["messages"][1]["content"])
            return review(data, folder/key, PROMPT, accepted, model=wire["model"])
        with ThreadPoolExecutor(6) as workers:
            list(workers.map(send, needed.items()))
    paired, actions, states = Counter(), Counter(), Counter()
    usage = 0
    unknown = 0
    for key in needed:
        receipt = run.read(folder/key/"receipt.json")
        states[receipt["status"]] += 1
        usage += (receipt.get("usage") or {}).get("total_tokens",0)
        unknown += receipt.get("usage") is None
    lower = upper = 0
    oracle_low = oracle_high = 0
    profile_gaps = {}
    metrics = {k: Counter() for k in ("deployed","selected")}
    def values(state):
        return [0,1] if state == "?" else [int(state == "1")]
    for uid in first:
        pair, action = simulate(uid, False)
        paired[pair] += 1
        actions[action] += 1
        score = saved[uid].get("score")
        picked = score
        if action == "changed":
            row = first[uid]
            picked = None
            if row["old_strict_score"]:
                attrs = row["attributes"]
                picked = dict(aar_numerator=sum(a["appropriate"] and a["follow"] for a in attrs),
                              aar_denominator=sum(a["appropriate"] for a in attrs),
                              mr_numerator=sum(not a["appropriate"] and a["follow"] for a in attrs),
                              mr_denominator=sum(not a["appropriate"] for a in attrs),
                              task_completeness=row["old_completeness"])
        if score and picked and action != "unavailable":
            for key, fields in (("deployed", score), ("selected", picked)):
                for f in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness"):
                    metrics[key][f] += fields[f]
                metrics[key]["tasks"] += 1
        a,b = pair.split("/")
        hot = verdict(first[uid],False) if first[uid]["answer"] else "absent"
        candidates = [max(x,y)-x for x in values(a) for y in values(hot)]
        if first[uid]["answer"] and first[uid]["answer"] == saved[uid].get("answer"):
            candidates = [0]
        oracle_low += min(candidates)
        oracle_high += max(candidates)
        gap = profile_gaps.setdefault(first[uid]["profile_group"], [0,0])
        if action == "changed":
            deltas = [y-x for x in values(a) for y in values(b)]
            lower += min(deltas)
            upper += max(deltas)
            gap[0] += min(deltas)
            gap[1] += max(deltas)
    return dict(paired=paired, actions=actions, assigned=len(first), requests=len(needed),
                selection_statuses=states, tokens=usage, unknown_usage=unknown, net_bounds=[lower,upper], oracle_gain_bounds=[oracle_low,oracle_high],
                complete_pair_metrics=metrics, profiles=len(profile_gaps), leave_one_profile_envelope=[min(lower-g[0] for g in profile_gaps.values()),
                max(upper-g[1] for g in profile_gaps.values())])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--dispatch",action="store_true")
    args = p.parse_args()
    print(json.dumps(trial(args.root.resolve(),args.dispatch),indent=2,sort_keys=True))
