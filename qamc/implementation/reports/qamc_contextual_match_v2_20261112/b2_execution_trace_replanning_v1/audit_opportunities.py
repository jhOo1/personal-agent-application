"""Reconstruct the deployed writer inputs and deliveries without using native grades."""
from collections import Counter
import json
import os
from pathlib import Path

from open_contract import ROOT, READ, sha, archived_rows, writer_inventory, prepare_writer, revise, change_wire

HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / HERE.name / "private"
PARENT = ROOT / "b2_open_writer_contract_v1/private"
PIN = "0a013a8a994cf7d83ecd4e87b181ea096a948360243273a5942d58b96d243213"


def build():
    plan = READ(PARENT / "TRIAL_FROZEN.json")
    done = READ(PARENT / "SETTLED.json")
    if sha(plan) != done["freeze"] or sha(plan) != PIN:
        raise ValueError("Changed parent")
    arms = ("INCUMBENT", "COMPACT")
    answers = {(r["uid"], r["method"]): {k:r[k] for k in ("actor_status", "answer", "answer_sha256", "actor_request_sha256", "visible_ids", "use_channels")} for r in done["rows"] if r["method"] in arms}
    closed = READ(ROOT / "b2_closed_writer_regression_v1/private/TRIAL_FROZEN.json")
    origin = archived_rows()
    inventory = writer_inventory(origin, plan["service"])
    ids = sorted(plan["cards"], key=lambda uid:sha(["trace-opportunity-source-v1",uid]))
    rows = []
    for uid in ids:
        card = plan["cards"][uid]
        wire, packet, _ = prepare_writer(inventory[origin[uid]["actor_request_sha256"]], "MASK")
        edited = revise(packet)
        if edited is not packet:
            wire = change_wire(wire, edited)
        wire = closed["cards"][uid].get("off", wire)
        packet = json.loads(wire["messages"][1]["content"])
        if sha(wire) != card["ordinary_sha"] or len(answers)!=2*216:
            raise ValueError("Cannot reproduce deployed task")
        if not packet["history"]:
            continue
        outcomes = {}
        for arm in arms:
            end = answers[uid, arm]
            source = card["wires"][arm] if card["active"] else wire
            if (sha(source) != end["actor_request_sha256"] or source["messages"][1:] != wire["messages"][1:]
                    or end["visible_ids"] != [h["memory_id"] for h in packet["history"]]
                    or end["use_channels"] != packet["uses"]):
                raise ValueError("Wire, source exposure or use mismatch")
            if end["actor_status"] == "OK" and sha(end["answer"]) != end["answer_sha256"]:
                raise ValueError("Delivered answer hash differs")
            outcomes[arm] = {k:end[k] for k in ("actor_status","answer","answer_sha256","actor_request_sha256")}
        rows.append({"index":len(rows)+1,"uid":uid,"group":card["group"],"domain":card["domain"],"stratum":card["stratum"],
                     "compact_active":card["active"],"task":packet["task"],"history":packet["history"],
                     "uses":packet["uses"],"answers":outcomes})
    return {"parent":PIN,"assigned":len(ids),"rows":rows}


if __name__ == "__main__":
    os.umask(0o077)
    PRIVATE.mkdir(parents=True,exist_ok=True)
    result = build()
    path = PRIVATE / "DELIVERED_PACKET_INVENTORY.json"
    if path.exists() and READ(path)!=result:
        raise ValueError("Different writer exposure or outcomes")
    if not path.exists():
        path.write_text(json.dumps(result,ensure_ascii=False))
    rows=result["rows"]
    print(json.dumps({"parent":PIN,"inventory_sha256":sha(result),"assigned":216,"nonempty":len(rows),
                      "groups":len({(r['domain'],r['group']) for r in rows}),
                      "nonempty_by_domain":Counter(r["domain"] for r in rows)}))
