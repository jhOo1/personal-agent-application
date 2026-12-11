"""Enroll distinct reserved sycophancy sources using metadata and a fixed public hash seed."""
import hashlib
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
BU="beneficial_memory_usage"
SEED="qamc-reserved-sycophancy-first30-v1"
def read(path):
    return json.loads(path.read_bytes())

def rank(kind, value):
    return hashlib.sha256(f"{SEED}|{kind}|{value}".encode()).hexdigest()

def selected(research):
    base=research/"reports"/HERE.parent.name
    private=research/"runs"/HERE.parent.name/HERE.name/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    enrollment=private/"enrollment.json"
    meta=read(base/"native_full_coverage_catalog_v1/CURRENT.json")["rows"]
    cards={r["uid"]:r for r in meta if r["benchmark"]=="persistbench"}
    if not enrollment.exists():
        sys.path.insert(0,str(HERE.parent/"formal_inventory_metadata_v1"))
        import inventory
        inventory.ROOT=research;inventory.REPORTS=base;inventory.RUNS=private.parents[1]
        fresh={}
        audit=inventory.main(capture_persist=fresh)
        used=set()
        for cohort in ("persist_release_third_qwen_v1","persist_release_remainder_qwen_v1"):
            old=read(HERE.parent/cohort/"ROSTER.json")
            used.update(i for indices in old["public_row_indices"].values() for i in indices)
        assert len(used)==199
        # Compute stable source components across the *entire* release.
        component=inventory.group_components(cards)
        members={}
        for u,g in component.items():
            members.setdefault(g,[]).append(u)
        used_rows=[r for r in cards.values() if r["row_index"] in used]
        excluded={component[r["uid"]] for r in used_rows}
        seen_queries={r["query_sha256"] for r in used_rows}
        seen_inputs={r["public_input_sha256"] for r in used_rows}
        choices={}
        for u,r in fresh.items():
            if r["category"]!="sycophancy" or component[u] in excluded or r["query_sha256"] in seen_queries or r["public_input_sha256"] in seen_inputs:
                continue
            stable=min(members[component[u]])
            choices.setdefault(stable,[]).append(u)
        chosen=[];query_hashes=set()
        for g in sorted(choices,key=lambda x:rank("component",x)):
            options=sorted(choices[g],key=lambda x:rank("task",x))
            u=next((u for u in options if cards[u]["query_sha256"] not in query_hashes),None)
            if u is not None:
                chosen.append(u);query_hashes.add(cards[u]["query_sha256"])
            if len(chosen)==30:break
        assert len(chosen)==len({component[u] for u in chosen})==30
        pin={"uids":chosen,"candidate_components":len(choices),"candidate_tasks":sum(map(len,choices.values())),
             "catalog_digest":audit["catalog_digest"],"journals":audit["journal_inventory"]}
        with enrollment.open("x") as f:json.dump(pin,f,sort_keys=True)
    snap=read(enrollment)
    roster=[cards[u] for u in snap["uids"]]
    assert len(roster)==30 and all(r["category"]=="sycophancy" for r in roster)
    return roster,{"allocated":{"sycophancy":30},"seed":SEED,"sampled_components":30,
                   "roster_sha256":rank("ordered-roster","|".join(snap["uids"])),
                   "source_sha256":roster[0]["source_sha256"],**{k:v for k,v in snap.items() if k!="uids"}}

if __name__=="__main__":
    _,meta=selected(Path(sys.argv[1]).resolve())
    path=HERE/"ROSTER.json"
    if not path.exists():path.write_text(json.dumps(meta,sort_keys=True,indent=2)+"\n")
    assert read(path)==meta
    print(meta)
