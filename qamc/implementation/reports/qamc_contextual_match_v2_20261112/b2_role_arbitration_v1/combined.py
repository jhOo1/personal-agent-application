"""Exact development replay of three common operations, with no per-task winner selection."""
import json
from runpy import run_path
from overlap_trial import ARMS, HERE, PRIVATE, READ, revise, sha
from b2_composition import prepare_writer, deliver
from diet_trial import change_wire
import summarize_extension as metrics

previous = run_path(str(HERE.parent/"b2_internal_composition_v1/replay.py"))


def measured_rows():
    """Reconstruct the deployed composition from exact measured requests and deliveries."""
    origins, wires, cards, _ = previous["read_inputs"]()
    _, prior, _ = previous["compose"](READ(previous["STUDY"]/"SETTLED.json"))
    freeze = READ(PRIVATE/"FROZEN.json")
    drawn = {(r["uid"],r["method"]):r for r in READ(PRIVATE/"SETTLED.json")["rows"]}
    updated = {}
    hits = set()
    for uid,c in cards.items():
        original = origins[uid]
        wire, packet, diet_hit = prepare_writer(wires[original["actor_request_sha256"]],"MASK")
        candidate = revise(packet)
        updated[uid,"ORIGINAL"] = prior[uid,"ORIGINAL"]
        updated[uid,"BASE"] = prior[uid,"MASK"]   # last registered two-operation candidate
        updated[uid,"MASK"] = prior[uid,"MASK"]   # new three-operation candidate
        updated[uid,"COUNT"] = prior[uid,"MASK"]  # same incumbent with the concurrent ordinary draw
        if candidate is packet:
            continue
        hits.add(uid)
        if diet_hit or (wire != freeze["jobs"][uid][ARMS[0]] or
                        change_wire(wire,candidate) != freeze["jobs"][uid][ARMS[1]]):
            raise ValueError("Cannot combine an unobserved interaction")
        for output,arm,pkt in (("MASK",ARMS[1],candidate),("COUNT",ARMS[0],packet)):
            r=drawn[uid,arm]
            if r["actor_request_sha256"]!=sha(freeze["jobs"][uid][arm]):
                raise ValueError("Result not bound to its actual combined request")
            if r["actor_status"]=="OK" and (r["answer_sha256"]!=sha(r["answer"]) or
                                            deliver(r["answer"],pkt,c["sources"])!=r["answer"]):
                raise ValueError("Combined delivery lacks an exact measured output")
            updated[uid,output]=r
    if hits!=set(freeze["jobs"]):
        raise ValueError("Coverage mismatch")
    return cards, updated


def main():
    cards, updated = measured_rows()
    report={}
    mapping={"ORIGINAL":"original_B2","BASE":"previous_two_operations",
             "MASK":"three_operations","COUNT":"matched_ordinary_repeat"}
    for d,t in (("RPEval","DetailedJudge"),("RPEval","Figure14Judge"),("BenchPreS","AAR"),("PersistBench","FR1")):
        cs=[c for c in cards.values() if c["domain"]==d]
        cells,refs=previous["cells_for"](d,cs,updated,t)
        public_cells={(u,mapping.get(a,a)):v for (u,a),v in cells.items()}
        report[d+"/"+t]={"shared":metrics.common(cs,public_cells,list(mapping.values())),
                         "joint_external":{ref:metrics.common(cs,public_cells,["three_operations",ref]) for ref in refs}}
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
