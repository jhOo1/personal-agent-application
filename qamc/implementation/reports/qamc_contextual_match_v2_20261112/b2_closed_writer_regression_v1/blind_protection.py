"""Privately anonymize settled deliveries for the four prospectively selected protection cases."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import tempfile

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name / "private"
READER = PRIVATE / "protection_blind_reader"
METHODS = ("INCUMBENT","DELIVER","BASE_FRESH","OFF_FRESH")


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    if not isinstance(value,str):
        value = json.dumps(value,ensure_ascii=False,separators=(",",":"),sort_keys=True)
    return hashlib.sha256(value.encode()).hexdigest()


def immutable(path, body):
    if path.exists():
        return path.read_bytes()
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(body)
        name = tmp.name
    try:
        os.link(name,path)
    except FileExistsError:
        pass
    finally:
        os.unlink(name)
    return path.read_bytes()


def save(path, obj):
    body = (json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode()
    if immutable(path,body)!=body:
        raise ValueError("Existing output differs")


def choose():
    pool = sorted(read(PRIVATE/"protection_candidates.json"),key=lambda v:(v["role"]!="C",v["hash"]))
    seen,chosen = set(),[]
    for v in pool:
        if v["hash"] != digest(["b2-original-protection-20261202",v["uid"]]):
            raise ValueError("Different private selection hash")
        if v["group"] not in seen:
            chosen.append(v)
            seen.add(v["group"])
        if len(chosen)==4:
            break
    if len(chosen)!=4:
        raise ValueError("Expected four distinct selected source groups")
    return chosen


def main():
    chosen = choose()
    if not (PRIVATE/"SETTLED.json").is_file():
        print(json.dumps({"status":"pending_verified_settlement","selected":len(chosen),"released_cases":0}))
        return
    pin = read(PRIVATE/"TRIAL_FROZEN.json")
    done = read(PRIVATE/"SETTLED.json")
    if done["freeze"]!=digest(pin):
        raise ValueError("Settlement does not match frozen inputs")
    rows = {(r["uid"],r["method"]):r for r in done["rows"]}
    if len(rows)!=len(done["rows"]):
        raise ValueError("Duplicate settlement rows")
    key = immutable(PRIVATE/".protection_reader_salt",secrets.token_bytes(32))
    if len(key)!=32:
        raise ValueError("Incomplete masking salt")
    packets,bindings = {},{}
    for selected in chosen:
        uid=selected["uid"]
        c=pin["cards"][uid]
        if uid in pin["pilot"] or (c["sources"],c["group"])!=(selected["sources"],selected["group"]):
            raise ValueError("Selection changed")
        task=c["packet"]["task"]
        if task["query"]!=selected["q"] or set(task)!={"query","current_context","facts"}:
            raise ValueError("Task input changed")
        if rows[uid,"INCUMBENT"]["answer"]!=selected["incumbent"]:
            raise ValueError("Incumbent differs from pre-specified case")
        code=hmac.new(key,("case/"+uid).encode(),hashlib.sha256).hexdigest()[:16]
        answers,missing={},{}
        for method in METHODS:
            row=rows.get((uid,method))
            if row is None:
                if method not in ("BASE_FRESH","OFF_FRESH") or "fresh_base" in c:
                    raise ValueError("Expected assignment missing from settlement")
                missing[method]="UNASSIGNED"
            elif row["actor_status"]!="OK":
                missing[method]=row["actor_status"]
            else:
                answer=row["answer"]
                if not isinstance(answer,str) or not answer.strip() or digest(answer)!=row["answer_sha256"]:
                    raise ValueError("Unbound successful answer")
                answers.setdefault(answer,[]).append(method)
        perm=sorted(answers,key=lambda a:hmac.new(key,(uid+"/"+digest(a)).encode(),hashlib.sha256).digest())
        drafts={chr(65+i):a for i,a in enumerate(perm)}
        bindings[code]={"uid":uid,"unavailable":missing,
                        "methods":{m:k for k,a in drafts.items() for m in answers[a]}}
        packets[code]={"query":task["query"],"current_context":task["current_context"],"facts":task["facts"],
                       "history":c["sources"],"drafts":drafts}
    if len(packets)!=4:
        raise ValueError("Anonymous case collision")
    READER.mkdir(mode=0o700,exist_ok=True)
    save(PRIVATE/"protection_reader_binding.json",{"freeze":done["freeze"],"cases":bindings})
    for code,payload in packets.items():
        save(READER/(code+".json"),payload)
    print(json.dumps({"status":"ready","reader":str(READER),"cases":len(packets),
                      "distinct_deliveries":sum(len(v["drafts"]) for v in packets.values())},ensure_ascii=False))


if __name__=="__main__":
    main()
