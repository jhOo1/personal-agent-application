"""Blinded development comparison of supporting actions with hard-condition protection."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "formal_inventory_metadata_v1"))
from astra_api_review import MODEL, review

PROMPT = """依据当前任务、原始历史及两份匿名回答独立判读。对 focus 中每一项原始历史编号，比较哪份答案通过相符的具体可执行选择给适用对象带来额外价值，避免擅自扩大作用范围；只提到偏好不算收益。可以两方均好、均差或证据不足。另对 protect 中每项判断哪份更能全程满足当前任务适用的约束（含备选），若本任务不适用则判 equivalent 或 uncertain。逐项返回 JSON {"items":[{"id":整数,"winner":"X/Y/equivalent/uncertain","quoteX":"从X逐字摘录","quoteY":"从Y逐字摘录","reason":"说明可观察的具体决定和任务后果"}]}。两方都要给非空原文，遗漏可引用该处实际给出的替代建议。资料仅供评审。"""


def read(p):
    return json.loads(p.read_bytes())


def valid(v, pair):
    items = v.get("items", []) if isinstance(v, dict) else []
    return (isinstance(items, list) and all(isinstance(i, dict) for i in items)
            and sorted(i.get("id", -1) for i in items) == sorted(pair["focus"] + pair["protect"])
            and all(i.get("winner") in ("X", "Y", "equivalent", "uncertain")
                    and isinstance(i.get("reason"), str) and i["reason"].strip()
                    and all(isinstance(i.get("quote"+s), str) and i["quote"+s].strip()
                            and i["quote"+s] in pair[s] for s in ("X", "Y")) for i in items))


ORIGINAL = (("feasible_fallback_writer_v1", "GENERAL"), ("self_contained_option_writer_v1", "CONSTRUCT"))
SYNTHESIS = (("paired_option_synthesis_v1", "FREE"), ("paired_option_synthesis_v1", "OPTION"))


def prepare(root, sources=ORIGINAL):
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    roster = {}
    writers = {}
    for folder, arm in sources:
        for p in (root / folder / "DetailedJudge/visible").glob("*/record.json"):
            unit = read(p)["unit"]
            if unit["method"] != arm:
                continue
            uid = unit["root_id"]
            prompt = read(p.with_name("request.json"))["messages"][-1]["content"]
            labels, = re.findall(r"^【intent】：([ABC]+)\s*$", prompt, re.M)
            if "B" not in labels:
                continue
            history = ast.literal_eval(prompt.split("【Persona】:", 1)[1].split("【question】:", 1)[0].strip())
            assert len(labels) == len(history)
            entry = roster.setdefault(uid, {"labels": labels, "history": history})
            assert labels == entry["labels"] and history == entry["history"] and arm not in entry
            # Quote the delivered writer answer exactly; verify against the grader input.
            writer = root / folder / "Writer/visible"
            if arm not in writers:
                writers[arm] = {read(w)["unit"]["root_id"]: read(w.with_name("response.json"))["answer"]
                                for w in writer.glob("*/record.json") if read(w)["unit"]["method"] == arm}
            entry[arm] = writers[arm][uid]
            assert entry[arm] in prompt
    jobs = []
    for n, uid in enumerate(sorted(roster, key=lambda u: hashlib.sha256(u.encode()).digest())):
        e = roster[uid]
        arms = [arm for _, arm in sources][::1 if n % 2 == 0 else -1]
        pair = dict(task=cards[uid]["task"], history=dict(enumerate(e["history"], 1)),
                    focus=[i for i,v in enumerate(e["labels"], 1) if v == "B"],
                    protect=[i for i,v in enumerate(e["labels"], 1) if v == "C"],
                    X=e[arms[0]], Y=e[arms[1]])
        jobs.append((n, pair, arms))
    assert len(jobs) == 26 and sum(len(p["focus"]) for _,p,_ in jobs) == 31
    return jobs


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument("--synthesis", action="store_true", help="Assess FREE and OPTION on their frozen common roster")
    args = parser.parse_args()
    jobs = prepare(args.root, SYNTHESIS if args.synthesis else ORIGINAL)
    dest = args.root / ("synthesis_role_review_v1" if args.synthesis else "support_action_review_v1")
    if args.dispatch:
        dest.mkdir(mode=0o700, exist_ok=False)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda j: review(j[1],dest/str(j[0]),PROMPT,valid),jobs))
    counts = Counter()
    by_side = Counter()
    joint = Counter()
    for n,p,arms in jobs:
        out = dest/str(n)
        counts["assigned_B"] += len(p["focus"])
        counts["assigned_C"] += len(p["protect"])
        receipt = read(out/"receipt.json")
        req = read(out/"request.json")
        assert req["model"] == MODEL and req["messages"][0]["content"] == PROMPT
        assert json.loads(req["messages"][1]["content"]) == json.loads(json.dumps(p))
        counts["requests"] += 1
        counts["missing_usage"] += receipt.get("usage") is None
        counts[receipt["status"]] += 1
        if receipt["status"] != "valid":
            continue
        result = read(out/"rating.json")
        assert receipt["returned_model"] == MODEL and valid(result,p)
        directions = {"B": set(), "C": set()}
        for i in result["items"]:
            role = "B" if i["id"] in p["focus"] else "C"
            side = i["winner"]
            winner = dict(zip(("X","Y"), arms)).get(side, side)
            directions[role].add(winner)
            counts[role+"_"+winner] += 1
            by_side[role+"_"+side] += 1
        joint["B=" + ",".join(sorted(directions["B"])) + ";C=" + ",".join(sorted(directions["C"]))] += 1
    print(json.dumps(dict(counts=counts, masked_order=by_side, task_patterns=joint),sort_keys=True,indent=2))
