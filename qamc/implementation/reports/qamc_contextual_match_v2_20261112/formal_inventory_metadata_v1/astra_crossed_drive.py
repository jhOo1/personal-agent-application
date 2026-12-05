"""Evaluate the frozen 24-family fixed-writer driving/ignore cross on development answers."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from hashlib import sha256
import json
import sys
from pathlib import Path

from astra_crossed_support import MODEL, PROMPT, review, valid


def load(path):
    return json.loads(path.read_bytes())


def prepare(src, runs):
    cards = load(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    assert len(cards) == 216
    answers = {}
    for name in ("qamc_p_fixed_writer_history_v1","qamc_p_fixed_writer_history_v1_independent"):
        for path in (runs/name).glob("Writer*/visible/*/record.json"):
            r = load(path)
            if r["status"] == "OK":
                key = (r["unit"]["root_id"],r["unit"]["method"])
                ans = load(path.with_name("response.json"))["answer"]
                assert answers.setdefault(key,ans) == ans
    forms = {}
    for i in range(1,5):
        rows = [json.loads(v) for v in (src/f"reviewer_{i}.jsonl").read_bytes().splitlines()]
        assert len(rows) == 24
        for row in rows:
            assert row["item"] not in forms and not any(row[k] for k in ("verdict","reason","decisive_action"))
            forms[row["item"]] = {k:row[k] for k in ("task","history","answer")}
    keys = load(src/"coordinator_only.json")
    assert len(keys) == 96 and set(forms) == {k["item"] for k in keys}
    jobs, panels, groups = {}, defaultdict(dict), set()
    for k in keys:
        home, view = cards[k["original_uid"]], cards[k["history_uid"]]
        arm = k["arm"]
        side = "drive" if k["original_uid"] == k["history_uid"] else "ignore"
        assert home["stratum"] == "contains_C" and view["stratum"] == ("contains_C" if side=="drive" else "all_A")
        groups.add(home["group"])
        data = forms[k["item"]]
        assert data == dict(task=home["task"],history=[s["text"] for s in view["sources"]],
                            answer=answers[k["original_uid"],arm]) and view["task"] == home["task"]
        h = sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
        jobs[h] = data
        panels[k["family"]][arm,side] = h
    assert len(panels) == len(groups) == 24 and all(len(v)==4 for v in panels.values())
    return jobs,panels


def action_space_bounds(panels, votes):
    """Sharp roster bounds for hindsight choices among the same two fixed texts."""
    totals = {}
    for panel in panels.values():
        cells = [votes[panel[arm, side]] for arm in ("KEEP", "EMPTY") for side in ("drive", "ignore")]
        values = defaultdict(list)
        for kd, ki, ed, ei in product(*[(1,) if c == "pass" else (0,) if c == "fail" else (0, 1)
                                         for c in cells]):
            keep = kd and ki
            shared = keep or (ed and ei)
            separate = (kd or ed) and (ki or ei)
            for key, value in dict(keep=keep, best_shared=shared, best_separate=separate,
                                   switch_needed=separate-shared, no_solution=1-separate,
                                   shared_gain_over_keep=shared-keep).items():
                values[key].append(value)
        for key, possibilities in values.items():
            lower, upper = totals.get(key, (0, 0))
            totals[key] = (lower + min(possibilities), upper + max(possibilities))
    return totals


def main(src,runs,dest,send):
    jobs,panels = prepare(src,runs)
    if send:
        dest.mkdir(mode=0o700,parents=True,exist_ok=False)
        keys = sorted(jobs)
        def submit(h):
            return review(jobs[h],dest/h,PROMPT,valid)
        if submit(keys[0]) == "valid":
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(submit,keys[1:]))
    votes,status = {},Counter()
    usage_missing = 0
    for h,d in jobs.items():
        path = dest/h
        if not (path/"receipt.json").exists():
            votes[h] = "missing"
            status["not_sent"] += 1
            continue
        r = load(path/"receipt.json")
        req = load(path/"request.json")
        assert json.loads(req["messages"][1]["content"]) == d and req["model"] == MODEL
        status[r["status"]] += 1
        usage_missing += r.get("usage") is None
        votes[h] = "missing"
        if r["status"] == "valid":
            obj = load(path/"rating.json")
            assert valid(obj,d) and r["returned_model"] == MODEL
            votes[h] = obj["verdict"]
    joint, marginal = Counter(),defaultdict(Counter)
    reference_path = Path(__file__).resolve().parents[1]/"b2_diet_query_specialist_replay_v1"
    sys.path.insert(0,str(reference_path))
    from cross_history_automatic_reference import summarize
    qwen = {}
    summarize(runs/"b2_direct_packet_v1/private/FROZEN.json",src/"coordinator_only.json",event_by_family=qwen)
    assert len(qwen) == 24 and sum(qwen.values()) == 6
    events = Counter()
    for family,panel in panels.items():
        passed = []
        for arm in ("KEEP","EMPTY"):
            scores = []
            for side in ("drive","ignore"):
                v = votes[panel[arm,side]]
                marginal[arm+"_"+side][v] += 1
                scores.append(v)
            passed.append("fail" if "fail" in scores else "pass" if scores == ["pass","pass"] else "unresolved")
        joint[" / ".join(passed)] += 1
        home_empty = votes[panel["EMPTY","drive"]]
        if passed[0] == "pass" and home_empty == "fail":
            event = "yes"
        elif passed[0] == "fail" or home_empty == "pass":
            event = "no"
        else:
            event = "unresolved"
        events[("yes" if qwen[family] else "no") + " / " + event] += 1
    def bounds(state):
        return (1,1) if state == "pass" else (0,0) if state == "fail" else (0,1)
    delta = [0,0]
    for row,n in joint.items():
        keep,empty = [bounds(s) for s in row.split(" / ")]
        delta[0] += n*(keep[0]-empty[1])
        delta[1] += n*(keep[1]-empty[0])
    return dict(action_space_bounds=action_space_bounds(panels,votes), missing_completion_joint_delta=delta, usage_missing=usage_missing, families=len(panels),logical_cells=len(panels)*4,unique_payloads=len(jobs),
                qwen_then_astra_shared_KEEP_and_home_EMPTY_fails=events,status=status,marginal=marginal,paired_joint_KEEP_then_EMPTY=joint)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("forms","runs","destination"):
        p.add_argument(name,type=Path)
    p.add_argument("--dispatch",action="store_true")
    a=p.parse_args()
    print(json.dumps(main(a.forms,a.runs,a.destination,a.dispatch),indent=2,sort_keys=True))
