"""Use real temperature-zero and first temperature-one draws with a masked ordinary choice."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from serve_two_letters import PROMPT, deliver
from two_letter_choice import accepted, inventory, review, run, sha, verdict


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
    def values(state):
        return [0,1] if state == "?" else [int(state == "1")]
    for uid in first:
        pair, action = simulate(uid, False)
        paired[pair] += 1
        actions[action] += 1
        if action == "changed":
            a,b = pair.split("/")
            deltas = [y-x for x in values(a) for y in values(b)]
            lower += min(deltas)
            upper += max(deltas)
    return dict(paired=paired, actions=actions, assigned=len(first), requests=len(needed),
                selection_statuses=states, tokens=usage, unknown_usage=unknown, net_bounds=[lower,upper])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--dispatch",action="store_true")
    args = p.parse_args()
    print(json.dumps(trial(args.root.resolve(),args.dispatch),indent=2,sort_keys=True))
