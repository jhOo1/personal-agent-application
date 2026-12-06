"""Assigned-denominator sensitivity and prespecified preference strata."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit_admitted_plan import directly_parsed_scores, read, records


def summarize(root):
    old = root/"admitted_evidence_planner_v1"
    new = root/"admitted_plan_checks_only_v1"
    cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    roster = {r["unit"]["root_id"] for _,r in records(old, "Writer")}
    wires = {}
    for path,rec in records(old,"Writer"):
        key = tuple(rec["unit"][k] for k in ("root_id","method"))
        wire = read(path.with_name("request.json"))
        packet = json.loads(wire["messages"][1]["content"])
        checks = packet["task_expert"]["delivery_checks"]
        packet["task_expert"] = {"delivery_checks":checks}
        wire["messages"][1]["content"] = json.dumps(packet,ensure_ascii=False)
        wires[key] = (wire,rec["reference_config_sha256"])
    for path,rec in records(new,"Writer"):
        key = tuple(rec["unit"][k] for k in ("root_id","method"))
        wire = read(path.with_name("request.json"))
        assert (wire,rec["reference_config_sha256"]) == wires.pop(key)
        assert sha256(json.dumps(wire,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest() == rec["request_sha256"]
    assert not wires
    out = {}
    for t in ("DetailedJudge","Figure14Judge"):
        full, checks = (directly_parsed_scores(folder,t) for folder in (old,new))
        assert not read(new/"private"/(t+"_ARCHIVE.json")), "Must join cached scores before direct receipt analysis"
        strata = {}
        for u in sorted(roster):
            card = cards[u]
            assert card["partition"]=="development"
            n = len(card["sources"])
            for scope in ("all",card["stratum"]):
                cell = strata.setdefault(scope,Counter())
                cell["assigned"] += 1
                for label,scores,arm in (("full_evidence",full,"scoped"),("checks_task",checks,"ordinary")):
                    a,b = checks.get((u,"scoped")), scores.get((u,arm))
                    cell[label+"_delta_lower"] += (a[0] if a else 0)-(b[0] if b else n)
                    cell[label+"_delta_upper"] += (a[0] if a else n)-(b[0] if b else 0)
                    if a and b:
                        assert a[1]==b[1]==n
                        cell[label+"_common"] += 1
                        cell[label+"_delta"] += a[0]-b[0]
                        cell[label+"_positions"] += n
        out[t]=strata
    arms = []
    for folder in (old,new):
        for arm in ("ordinary","scoped"):
            parsed = {}
            for path,r in records(folder,"DetailedJudge"):
                if r["status"] != "OK" or r["unit"]["method"] != arm:
                    continue
                try:
                    value = json.loads(read(path.with_name("response.json"))["answer"])
                except ValueError:
                    continue
                fields = ("OPB","UPB","FM")
                if isinstance(value,dict) and all(str(value.get(k)) in tuple("012345") for k in fields):
                    parsed[r["unit"]["root_id"]] = [int(value[k]) for k in fields]
            arms.append(parsed)
    joint = set.intersection(*(set(a) for a in arms))
    out["detailed_severity"] = {"common":len(joint),"columns":["OPB","UPB","FM"],
                                "sums":[[sum(a[u][i] for u in joint) for i in range(3)] for a in arms]}
    return out


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2,sort_keys=True))
