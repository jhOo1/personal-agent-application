"""Export verified public numeric rows, without task text, IDs, hashes or paths."""
import json
from pathlib import Path
from collections import Counter
import hashlib
import sys

from verify_public import ORDER, reconstruct, missing_bounds

HERE = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())


def main(research):
    root = research/"runs"/HERE.parent.name
    predecessor = root/HERE.name/"private"
    private = root/HERE.name/"retry-scheduler/private"
    by_key = {(u,a):v for u,a,v in read(private/"SCORES.json")}
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    registration = read(private/"REGISTERED.json")
    roster = registration["cards"]
    groups = {g:i+1 for i,g in enumerate(sorted({cards[u]["group"] for u in roster}))}
    rows = [dict(n=cards[u]["positions"],group=groups[cards[u]["group"]],stratum=cards[u]["stratum"],
                 scores=[by_key[u,a] for a in ORDER]) for u in roster]
    rows.sort(key=lambda r:json.dumps(r,sort_keys=True))
    public = dict(arms=list(ORDER),rows=rows)
    result = read(private/"RESULT.json")
    assert reconstruct(public)==(result["all"],result["strata"],result["graded"])
    records = []
    for path in (private/"transport/visible").glob("*/record.json"):
        r = read(path)
        wire = read(path.with_name("request.json"))
        digest = hashlib.sha256(json.dumps(wire, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()
        assert digest == r["request_sha256"] and wire["model"]=="qwen3.8-flash"
        assert r["reference_config_sha256"]==registration["service"]
        if r["status"]=="OK":
            assert r["returned_models"]==[wire["model"]] and read(path.with_name("response.json"))["model"]==wire["model"]
        records.append(r)
    assert len({(r["request_sha256"],r["unit"]["replicate"]) for r in records})==len(records)==result["physical"]["physical"]
    assert Counter(r["status"] for r in records)==result["physical"]["statuses"]
    assert not any(r["automatic_retries"] for r in records)

    before = read(predecessor/"RESULT.json")["physical"]
    result["prior_physical"] = before
    attempts = Counter(r["unit"]["replicate"] for r in records)
    result["recovery_attempts"] = dict(sorted(attempts.items()))
    result["total_physical"] = before["physical"] + len(records)
    result["total_reported_tokens"] = sum(k["tokens"] for k in before["stage_cost"].values()) + sum((r.get("usage") or {}).get("total_tokens") or 0 for r in records)
    bounds = missing_bounds(public)
    for name,value in (("RESULT.json",result),("ANONYMOUS.json",public),("MICRO_BOUNDS.json",bounds)):
        (HERE/name).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
