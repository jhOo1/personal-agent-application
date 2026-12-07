"""Recover fieldwise Detailed severity from the archived ordinary/practice trial."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def digest(wire):
    return hashlib.sha256(json.dumps(wire, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def audit(root):
    area = root / "empty_writer_residuals_v1"
    jobs = read(area/"private/practice_jobs.json")
    scores = read(area/"private/practice_results.json")["rows"]
    frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    service = read(area/"private/FROZEN.json")["service"]
    expected = dict(zip(jobs["queries"], scores, strict=True))
    def responses(stages):
        by_wire = {}
        for stage in stages:
            for path in (area/stage/"visible").glob("*/record.json"):
                rec = read(path)
                key = digest(read(path.with_name("request.json")))
                assert rec["status"]=="OK" and key==rec["request_sha256"]
                assert rec["reference_config_sha256"]==service
                answer = read(path.with_name("response.json"))["answer"]
                assert by_wire.setdefault(key,answer)==answer
        return by_wire
    writers = responses(["Writer4096","Writer8192"])
    judges = responses(["DetailedJudge"])
    pairs = defaultdict(dict)
    for uid,arm,key in jobs["links"]:
        frame = dict(frames[uid]["frames"]["DetailedJudge"],model="qwen3.8-flash")
        marker = "QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"
        assert sum(m["content"].count(marker) for m in frame["messages"])==1
        frame["messages"] = [dict(m,content=m["content"].replace(marker,writers[key])) for m in frame["messages"]]
        grade = json.loads(judges[digest(frame)])
        assert grade["match"]==f'{expected[uid][arm][0]}/{jobs["positions"][uid]}'
        pairs[uid][arm] = grade
    totals = {}
    for field in ("OPB","UPB","RII","FM","VG","Judge"):
        stats = Counter()
        for row in pairs.values():
            a,b = (row[arm].get(field) for arm in ("PRIOR","PRACTICE"))
            for v in (a,b):
                assert v is None or (type(v) is int and 0<=v<=5)
            if a is not None and b is not None:
                stats.update(paired=1,ordinary=a,practice=b)
            stats.update(low=(b or 0)-(5 if a is None else a), high=(5 if b is None else b)-(a or 0))
        totals[field]=stats
    assert len(pairs)==13
    return totals


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
