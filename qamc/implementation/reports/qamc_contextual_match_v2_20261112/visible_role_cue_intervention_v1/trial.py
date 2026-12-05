from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]/"runs"/HERE.parent.name


def read(path):
    return json.loads(path.read_bytes())


def order(value):
    return sha256(("visible-role-cues-1/"+str(value)).encode()).digest()


def prepare():
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    wires, groups, transfer = {}, defaultdict(list), set()
    for study in ("feasible_fallback_writer_v1","writer_by_visible_role_transfer_v1"):
        for p in (ROOT/study/"Writer/visible").glob("*/record.json"):
            meta = read(p)
            uid = meta["unit"]["root_id"]
            if meta["unit"]["method"] != "GENERAL":
                continue
            w = read(p.with_name("request.json"))
            packet = json.loads(w["messages"][1]["content"])
            ids = {s["memory_id"] for s in packet["history"]}
            roles = packet["uses"].get("influence",{}).get("positions",{})
            if not {"B","C"} <= {v for k,v in roles.items() if k in ids}:
                continue
            assert uid not in wires and json.dumps(packet,ensure_ascii=False) == w["messages"][1]["content"]
            wires[uid] = w
            if study == "feasible_fallback_writer_v1":
                groups[cards[uid]["group"]].append(uid)
            else:
                transfer.add(uid)
    assert len(transfer) == 3 and len(groups) >= 8
    selected = transfer | {min(groups[g],key=order) for g in sorted(groups,key=order)[:8]}
    jobs = {}
    for uid in sorted(selected,key=order):
        full = wires[uid]
        empty = deepcopy(full)
        packet = json.loads(empty["messages"][1]["content"])
        packet["uses"]["influence"]["positions"] = {}
        empty["messages"][1]["content"] = json.dumps(packet,ensure_ascii=False)
        jobs[uid] = {"FULL":full,"EMPTY_POSITIONS":empty}
    return jobs


if __name__ == "__main__":
    run_path(str(HERE.parent/"feasible_fallback_writer_v1/trial.py"))["run"](HERE.name,prepare())
