"""Check archived, ordinary-repeat and treated writer inputs byte for byte."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from qamc.common import sha


def read(p):
    return json.loads(p.read_bytes())


def audit(root):
    current = defaultdict(dict)
    for p in (root/"visible_role_cue_intervention_v1/Writer/visible").glob("*/record.json"):
        r = read(p)
        w = read(p.with_name("request.json"))
        assert r["request_sha256"]==sha(w)
        current[r["unit"]["root_id"]][r["unit"]["method"]] = w
    checked = Counter()
    for study in ("feasible_fallback_writer_v1","writer_by_visible_role_transfer_v1"):
        for p in (root/study/"Writer/visible").glob("*/record.json"):
            u = read(p)["unit"]
            if u["method"] != "GENERAL" or u["root_id"] not in current:
                continue
            arms = current[u["root_id"]]
            old = read(p.with_name("request.json"))
            assert old==arms["FULL"]
            packet = json.loads(old["messages"][1]["content"])
            roles = packet["uses"]["influence"]["positions"]
            visible = {s["memory_id"] for s in packet["history"]}
            assert {"B","C"} <= {v for k,v in roles.items() if k in visible}
            checked["assignments_removed"] += len(roles)
            checked["visible_source_occurrences_retained"] += len(visible)
            packet["uses"]["influence"]["positions"] = {}
            old["messages"][1]["content"] = json.dumps(packet,ensure_ascii=False)
            assert old==arms["EMPTY_POSITIONS"]
            checked["paired_wires_verified"] += 1
    assert len(current)==checked["paired_wires_verified"]==11
    return checked


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2,sort_keys=True))
