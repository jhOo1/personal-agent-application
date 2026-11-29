"""Reconcile generation cells with their recorded request and answer identities."""
from collections import Counter
from pathlib import Path
from statistics import median
import json

from audit_cache import RUNS, candidate_wires, read
from qamc.common import sha

RUN = RUNS / Path(__file__).resolve().parent.name


def archive_cells():
    f = RUN/"private/ContractActor_CACHE.json"
    return {row["request_sha256"]:row["answer"] for _,_,row in read(f)
            if row["status"]=="OK" and row.get("answer")}


def audit():
    expected = {(uid,arm):sha(wire) for (uid,arm),wire in candidate_wires(include_common=True)[0].items()}
    answers = archive_cells()
    reused = len(answers)
    outcomes = Counter()
    tokens = 0
    missing_usage = 0
    for path in RUN.glob("ContractActor/visible/*/record.json"):
        receipt = read(path)
        request_hash = receipt["request_sha256"]
        if request_hash != sha(read(path.with_name("request.json"))):
            raise ValueError("Actual generation hash changed")
        outcomes[receipt["status"]] += 1
        usage = (receipt.get("usage") or {}).get("total_tokens")
        missing_usage += usage is None
        tokens += usage or 0
        if receipt["status"] == "OK":
            assert request_hash not in answers
            answers[request_hash] = read(path.with_name("response.json"))["answer"]
    if len(outcomes)==0 or sum(outcomes.values())+reused!=len(set(expected.values())):
        raise ValueError("Generation stage not settled")
    logical = {(uid,arm):answers[wire] for (uid,arm),wire in expected.items() if wire in answers}
    per_arm = {}
    for name in ("common_full","common_empty","figure17_full","figure17_empty"):
        outputs = [text for (_,arm),text in logical.items() if arm==name]
        per_arm[name] = dict(tasks=len(outputs),unique_outputs=len(set(outputs)),
                             median_chars=median(map(len,outputs)) if outputs else None)
    exact = {}
    for exposure in ("full","empty"):
        a,b = ("common_"+exposure,"figure17_"+exposure)
        common = [(logical[u,a],logical[u,b]) for u,k in expected if k==a and (u,a) in logical and (u,b) in logical]
        exact[exposure] = dict(common=len(common),identical=sum(x==y for x,y in common))
    return dict(new_calls=sum(outcomes.values()),archive_reused=reused,
                reported_tokens=tokens,missing_usage=missing_usage,status=outcomes,
                per_arm=per_arm,exact_answer_pairs=exact)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True))
