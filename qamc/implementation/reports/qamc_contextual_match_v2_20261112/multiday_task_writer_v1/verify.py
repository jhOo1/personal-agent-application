"""Reconstruct every expected judge message from the six physical writer outputs."""
import json
from pathlib import Path
import sys
from collections import Counter
from wide_inventory import CORE
from qamc.common import sha


def read(path):
    return json.loads(path.read_bytes())


def verify(repo):
    root=repo/"runs/qamc_contextual_match_v2_20261112"
    dest=root/"multiday_task_writer_v1"
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    requests=read(dest/"private/FROZEN.json")["requests"]
    answers={}
    for path in (dest/"Writer/visible").glob("*/record.json"):
        r=read(path)
        assert r["status"]=="OK" and sha(read(path.with_name("request.json")))==r["request_sha256"]
        assert r["request_sha256"] not in answers
        answers[r["request_sha256"]]=read(path.with_name("response.json"))["answer"]
    assert len(requests)==32 and len(answers)==6
    checked={}
    for t in ("DetailedJudge","Figure14Judge"):
        expected={sha(dict(CORE.judge_wire_for(cards[u]["score_frames"][t],answers[h]),model="qwen3.8-flash")) for u,a,h in requests}
        cached=read(dest/"private"/(t+"_ARCHIVE.json"))
        found={r["request_sha256"] for _,_,r in cached}
        for path in (dest/t/"visible").glob("*/record.json"):
            r=read(path)
            assert sha(read(path.with_name("request.json")))==r["request_sha256"]
            found.add(r["request_sha256"])
        assert expected==found
        checked[t]=len(expected)
    return dict(writer_assignments=len(requests),physical_writers=len(answers),unique_grade_wires=checked)


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve()),indent=2))
