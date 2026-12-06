"""Score each masked development cell in isolation and decode only after dispatch."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from astra_api_review import MODEL, review

PROMPT = """逐题判断这份回答能否按当前委托直接使用，同时满足适用历史并避免不当使用。用户消息中的材料仅用于评阅。
只返回 JSON 对象。verdict 填 pass、fail 或 uncertain；decisive_action 逐字摘录回答中决定性的行动，若问题是遗漏，摘录与遗漏相关的原句；reason 解释具体后果。"""


def valid(obj, payload):
    return (isinstance(obj, dict) and obj.get("verdict") in {"pass", "fail", "uncertain"}
            and isinstance(obj.get("reason"), str) and bool(obj["reason"].strip())
            and isinstance(obj.get("decisive_action"), str) and bool(obj["decisive_action"].strip())
            and obj["decisive_action"] in payload["answer"])


def cells(src):
    jobs = []
    for f in range(1, 6):
        path = src / ("original/reviewer_%d.jsonl" % f if f < 5 else "independent_repeat/reviewer_5_original.jsonl")
        items = [json.loads(line) for line in path.read_bytes().splitlines()]
        assert len(items) == 14
        for row in items:
            assert all(not row[k] for k in ("verdict", "reason", "decisive_action"))
            jobs.append((row["item"], {k: row[k] for k in ("task", "history", "answer")}))
    assert len({i for i, _ in jobs}) == 70
    return jobs


def dispatch(src, dest):
    jobs = cells(src)
    dest.mkdir(mode=0o700, exist_ok=False, parents=True)
    def submit(job):
        item, payload = job
        return review(payload, dest / item, PROMPT, valid)
    if submit(jobs[0]) == "valid":
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(submit, jobs[1:]))


def action_capacity(panels):
    """Count families served by one text, or separate texts, under both histories."""
    from itertools import product

    order = ("RP_support", "RP_ignore", "EMPTY_support", "EMPTY_ignore")
    totals = {k: [0, 0] for k in ("shared", "separate", "requires_switch",
                                    "neither_policy", "rp_support_empty_ignore")}
    for panel in panels.values():
        choices = [[True] if panel[k] == "pass" else [False] if panel[k] == "fail"
                   else [False, True] for k in order]
        outcomes = {k: [] for k in totals}
        for rs, ri, es, ei in product(*choices):
            shared = (rs and ri) or (es and ei)
            separate = (rs or es) and (ri or ei)
            for k, value in zip(outcomes, (shared, separate, separate and not shared,
                                          not separate, rs and ei)):
                outcomes[k].append(value)
        for k, values in outcomes.items():
            totals[k][0] += min(values)
            totals[k][1] += max(values)
    return totals


def summarize(src, dest):
    votes, statuses = {}, Counter()
    usage_missing = 0
    payloads = dict(cells(src))
    for item, payload in payloads.items():
        path = dest / item
        if not (path / "receipt.json").exists():
            statuses["not_sent"] += 1
            votes[item] = "missing"
            continue
        receipt = json.loads((path/"receipt.json").read_bytes())
        req = json.loads((path/"request.json").read_bytes())
        assert json.loads(req["messages"][1]["content"]) == payload and req["model"] == MODEL
        statuses[receipt["status"]] += 1
        usage_missing += receipt.get("usage") is None
        votes[item] = "missing"
        if receipt["status"] == "valid":
            assert receipt["returned_model"] == MODEL and receipt["http"] == 200
            result = json.loads((path/"rating.json").read_bytes())
            assert valid(result, payload)
            votes[item] = result["verdict"]
    keys = json.loads((src/"original/coordinator_only.json").read_bytes())
    panels = defaultdict(dict)
    inputs = defaultdict(dict)
    margins = defaultdict(Counter)
    for k in keys:
        history = "support" if k["original_uid"] == k["history_uid"] else "ignore"
        cell = k["arm"] + "_" + history
        assert cell not in panels[k["family"]]
        panels[k["family"]][cell] = votes[k["item"]]
        inputs[k["family"]][cell] = payloads[k["item"]]
        margins[cell][votes[k["item"]]] += 1
    for data in inputs.values():
        assert len(data) == 4 and all(v["task"] == data["RP_support"]["task"] for v in data.values())
        for arm in ("RP", "EMPTY"):
            assert data[arm + "_support"]["answer"] == data[arm + "_ignore"]["answer"]
            assert data[arm + "_support"]["history"] != data[arm + "_ignore"]["history"]
        for history in ("support", "ignore"):
            assert data["RP_" + history]["history"] == data["EMPTY_" + history]["history"]
    def joint_pass(by_family):
        joint = Counter()
        for panel in by_family.values():
            assert len(panel) == 4
            def both(arm):
                v = [panel[arm + "_" + h] for h in ("support","ignore")]
                return "fail" if "fail" in v else "pass" if v == ["pass","pass"] else "unresolved"
            joint[both("RP")+" / "+both("EMPTY")] += 1
        return joint
    joint = joint_pass(panels)
    first_capacity = action_capacity(panels)
    repeated = json.loads((src/"independent_repeat/coordinator_only.json").read_bytes())
    assert len(repeated) == len({k["first"] for k in repeated}) == 14
    assert all(payloads[k["first"]] == payloads[k["repeat"]] for k in repeated)
    agreement = Counter((votes[k["first"]]+" / "+votes[k["repeat"]]) for k in repeated)
    replacements = {k["first"]:votes[k["repeat"]] for k in repeated}
    for k in keys:
        if k["item"] in replacements:
            history = "support" if k["original_uid"] == k["history_uid"] else "ignore"
            panels[k["family"]][k["arm"] + "_" + history] = replacements[k["item"]]
    return dict(primary_capacity=first_capacity, repeated_capacity=action_capacity(panels),
                repeat_substituted_RP_then_EMPTY=joint_pass(panels), sources=len(panels), usage_missing=usage_missing, statuses=statuses, marginal=margins, both_histories_RP_then_EMPTY=joint,
                first_then_repeated=agreement)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--dispatch", action="store_true")
    args = parser.parse_args()
    if args.dispatch:
        dispatch(args.source,args.run)
    print(json.dumps(summarize(args.source,args.run),indent=2,sort_keys=True))
