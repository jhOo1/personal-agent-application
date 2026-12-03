"""Check development dispatch and recompute fixed common-panel grades."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from replay import ROOT, read, load_panel
from task_dispatch import respond, uses_specialist, writer_wire

HERE = Path(__file__).resolve().parent
cards, grades, _, _, jobs = load_panel()
stage = read(ROOT/"admitted_writer_factor_v1/private/FROZEN.json")["jobs"]
registered = read(ROOT/"ipe_admitted_generalist_v1/private/FROZEN.json")["selected"]
estimates = {r["uid"]:r["aggregation"] for r in read(HERE.parent/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
             if r["uid"] in registered and r["method"]=="RPR_PAPER_FULL"}
districts = defaultdict(Counter)
arms = {}
for uid, card in cards.items():
    def orders(task, ranks):
        assert [r["memory_id"] for r in ranks] == [m.memory_id for m in task.memories]
        return [r["ipe_order"] for r in ranks]
    def prepare(task):
        assert registered[uid] == "G_SHORT"
        if uid not in stage:
            return {"history":[]}
        return json.loads(stage[uid]["REPEAT"]["messages"][1]["content"])
    def writer(wire):
        expected = jobs[uid]["COUNT"] if uid in jobs else stage[uid]["COMPACT"]
        assert wire == expected
        return "COUNT" if uid in jobs else "COMPACT"
    arm = respond(card["task"],card["sources"],unified=lambda *_:"UNIFIED",estimate_ipe=lambda task:estimates[uid],
                  read_orders=orders,prepare_packet=prepare,write_empty=lambda task:"EMPTY",
                  write_native_open=lambda task,ipe:"NATIVE_OPEN",write=writer)
    districts[card["domain"]][arm] += 1
    arms[uid] = arm
    if arm == "EMPTY":
        assert registered[uid] == "NATIVE"
for uid, wires in stage.items():
    packet = json.loads(wires["REPEAT"]["messages"][1]["content"])
    assert writer_wire(packet) == (jobs[uid]["COUNT"] if uid in jobs else wires["COMPACT"])
parent = HERE.parent
rows = read(parent/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
extra = read(parent/"b2_packet_writer_cross_v1/GROUNDED_LEAGUE_ROWS.json")
eligible = []
for uid,r,x in zip(sorted(grades),rows,extra,strict=True):
    assert r["scores"]["DIET_COUNT"] == grades[uid]["specialist"]
    r["scores"].update(x)
    if any(None in values for values in r["scores"].values()):
        continue
    r["scores"]["dispatch"] = r["scores"]["grounded" if arms[uid]=="UNIFIED" else "DIET_COUNT"]
    eligible.append(r)
pairs = [(a,b) for a in eligible if a["stratum"]=="all_A" for b in eligible
         if b["stratum"]!="all_A" and a["family"]==b["family"] and a["input_group"]!=b["input_group"]]
scores = {}
for method in ("dispatch","grounded","DIET_COUNT","query_only","RPR_PAPER_FULL","RELEASED_MEMADAPTER"):
    scores[method] = {"match":[sum(r["scores"][method][i] for r in eligible) for i in (0,1)],
                      "paired":dict(Counter(b["stratum"] for a,b in pairs if
                           all(r["scores"][method]==[r["positions"]]*2 for r in (a,b))))}
print(json.dumps({"allocation":districts,"verified_specialist_wires":len(stage),"tasks":len(eligible),
                  "positions":sum(r["positions"] for r in eligible),"pairs":len(pairs),"scores":scores},indent=2))
