"""Replay every writing switch without the network and check route disjointness."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

import veto_run as study
import decision_policy as policy
from confirmation_results import TRACKS, require
from routing_check import advice_cases
from panel import partition
from support_results import load

old = study.old
gate = study.gate
u = old.u


def check(root, out, assets, letters):
    study.b.fill.bridges(root.resolve())
    cases, jobs = old.prepare(root)
    cards = partition(root.resolve())[0]
    eligible = set()
    for i,c in cards.items():
        task, history = c["task"], c["sources"]
        if policy.action(task, history) == "check_authority":
            require(u.branch(task, history) == "keep", "Overlapping intervention")
            eligible.add(i)
        else:
            require(policy.action(task, history) == u.branch(task, history), "Changed history branch")
    require(eligible == {int(k.split("-")[0]) for k in cases} and len(cards) == 500,
            "Different writing pool")
    advice, assignments = 0, 0
    for _,task,history,_ in advice_cases(assets/"rp.zip"):
        require(policy.action(task, history) == u.branch(task, history), "Unexpected advice intervention")
        advice += 1
    full = u.letters.lp.benchmark(letters)
    rows, _ = full.dataset(letters)
    for r in rows:
        _,task,history,_ = full.public(r["prompt"])
        require(policy.action(task, history) == u.branch(task, history), "Changed structured letter")
        assignments += 1
    require(advice == 600 and assignments == 390, "Different input counts")
    cache = study.local_client(out)
    counts, switches = {}, {}
    for wave, client in (("old", cache), ("new", study.Fresh(cache))):
        selected = Counter()
        switches[wave] = {}
        for key, case in cases.items():
            task, records, card = case
            reader = old.Reader(client, key)
            replacement = policy.request(reader, key, task, records, policy.Incumbent())
            answers, active = study.deliveries(client, key, case)
            require(active == (replacement is not None), "Inconsistent action")
            expected = "assigned" if active else "repeat"
            if active:
                # The full packet may retain task decisions. None may retain a source.
                body = json.loads(replacement["messages"][1]["content"])
                require(body["assignment"] == task and all(not d["evidence"] for d in body["decisions"]),
                        "Expected a task-only delivery")
                selected[card["track"]] += 1
            folder = old.NAME if wave == "old" else study.NAME
            receipt = json.loads((out / folder / (key+".json")).read_bytes())
            digest = jobs[key] if wave == "old" else study.b.fill.sha([study.LOCK, key, case])
            require(receipt["input"] == digest and receipt["policy"] == study.FINGERPRINT and
                    receipt["answers"][expected] == study.b.fill.sha(answers[expected]),
                    "Wrong delivery or writer source")
            if wave == "old":
                require(active == load("commission")["rows"][key]["same"]["blank"], "Old switch mismatch")
            else:
                require(active == receipt["veto"], "New switch mismatch")
            switches[wave][key] = active
        counts[wave] = [selected[t] for t in TRACKS]
    return dict(advice=advice, letters=assignments, persistence=len(cards), eligible=len(eligible),
                positions=len(cases), switches=counts,
                agree=sum(v == switches["old"][k] for k,v in switches["new"].items()))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("root","out","assets","letters"):
        p.add_argument(name, type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = check(args.root, args.out, args.assets, args.letters)
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(result == load("writing_check"), "Verification changed")
    print(result)
