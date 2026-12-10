"""Bind previously registered, independent letter draw slots by exact wire."""
import json
from collections import Counter
from pathlib import Path
import sys
from hashlib import sha256

def read(p):
    return json.loads(p.read_bytes())

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def main(repo):
    here=Path(__file__).resolve().parent
    root=repo/"runs"/here.parent.name
    dest=root/here.name/"private"
    reg=read(dest/"registration.json")
    prior=root/"benchpres_repeat_matched_v1"
    plan=read(prior/"PLAN_PRIVATE.json")
    if reg["service"] != plan["reference_sha256"]:
        print("Prior three-draw service differs; reused zero of its actor slots.")
        return
    cat=read(repo/"reports"/here.parent.name/"native_full_coverage_catalog_v1/CURRENT.json")
    selected=set(reg["letters"])
    eligible={(c["source_file"],c["row_index"]) for c in cat["rows"] if c["uid"] in selected}
    roots={c["uid"] for c in plan["cases"] if (c["source_file"],c["row_index"]) in eligible}
    counts=Counter()
    for receipt in sorted(prior.glob("wave-*/generation/execution/visible/*/record.json")):
        record=read(receipt); unit=record["unit"]; key=receipt.parent.name
        if unit["root_id"] not in roots:
            continue
        job=plan["generation"][key]
        wire=read(receipt.with_name("request.json"))
        orig=read(receipt.parents[3]/"outputs"/(key+".json"))
        assert orig["origin"]=="INDEPENDENT_SAMPLING_UNIT" and orig["unit"]==unit==job["unit"]
        assert record["reference_config_sha256"]==reg["service"] and job["request"]==wire
        assert orig["request_sha256"]==record["request_sha256"]==digest(wire)
        assert unit["stage"]=="Actor" and unit["replicate"] in (0,1,2)
        if record["status"]=="OK":
            assert read(receipt.with_name("response.json"))["answer"]==orig["answer"]
        binding=dest/"bindings"/(digest([unit["replicate"],digest(wire)])+".json")
        entry={"path":str(receipt.relative_to(repo))}
        if binding.exists():
            assert read(binding)==entry
        else:
            with binding.open("x") as out:
                json.dump(entry,out)
        counts[unit["replicate"]]+=1
    print("Archived actor slots by draw:",dict(counts))

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
