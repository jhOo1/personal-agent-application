"""Review a third archived answer on every resolved double miss; keep the exact focal contract."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
from runpy import run_path
from focal_score_agreement import paired_rows
from focal_review import MODEL, PROMPT, digest, read, review, valid

def run(root, dispatch):
    rows = paired_rows(root)
    failed = {u for u,a in rows.items() if all(v[0] in {"partial","absent","contradiction"} for v in a.values())}
    assert len(failed) == 4
    repo = root.resolve().parents[1]
    replay = repo/"reports"/root.name/"b2_rpe_author_aggregate_v1/replay.py"
    originals = run_path(str(replay))["original_rows"](failed)
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    jobs = {}
    for u in sorted(failed):
        c = cards[u]
        packet = dict(task=c["task"],history=[s["text"] for s in c["sources"]],answer=originals[u]["answer"],
                      focused_record=rows[u]["GENERAL"][2])
        assert packet["focused_record"] in packet["history"]
        jobs[digest(json.dumps(packet,sort_keys=True,ensure_ascii=False))] = packet
    dest = root/"natural_rp_focal_review_v1"
    if dispatch:
        dest.mkdir(exist_ok=False,mode=0o700)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda k: review(jobs[k],dest/k,PROMPT,valid), jobs))
    counts = Counter()
    for k,packet in jobs.items():
        req,receipt = read(dest/k/"request.json"),read(dest/k/"receipt.json")
        assert req["model"]==MODEL and req["messages"]==[dict(role="system",content=PROMPT),dict(role="user",content=json.dumps(packet,ensure_ascii=False))]
        assert receipt["status"] != "dispatching"
        if receipt["status"]=="valid":
            rating=read(dest/k/"rating.json")
            assert receipt["returned_model"]==MODEL and valid(rating,packet)
            counts[rating["verdict"]]+=1
        else:
            counts["missing"]+=1
    return dict(assigned=25,conditionally_reviewed=len(jobs),verdicts=dict(counts),
                missing_usage=sum(read(dest/k/"receipt.json").get("usage") is None for k in jobs))

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]),"--dispatch" in sys.argv),indent=2))
