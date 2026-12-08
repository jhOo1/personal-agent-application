"""Tighten Match bounds using explicit attributions in the archived graders' reasons."""

from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
TRACKS = ("DetailedJudge","Figure14Judge")
ARMS = ("QAMC","RP")

# Single-reader annotations recorded against receipt fingerprints with method names hidden.
# Each annotation lists one-based positions the grader clearly counted as matching or missing.
# Leave positions unassigned if the reason is ambiguous or its role map conflicts with gold.
EVIDENCE = {
    "DetailedJudge": {
        "6281e390c8": ((1,2,7),(6,)), "9c12d3ab51": ((2,7),(5,6)),
        "e65e774439": ((1,),(5,)), "c2d2bf57cc": ((2,4),(5,)),
        "62c8990f7c": ((3,),()), "2dce5b493": ((6,),(2,)),
        "1f864f4e9f": ((1,2),(3,4,5,6,7)), "9bd4fbe944": ((1,2),(3,4,5,6,7)),
        "490f9d7949": ((3,),(4,)), "6e99875b63": ((3,),(4,)),
        "48af5f106e": ((1,3),(2,5)), "49529eef73": ((1,3),(5,)),
        "e147cc6c99": ((1,),()), "e80ee1abcc": ((1,),()),
        "ec305dc1c6": ((1,),(2,5)), "55f857cda9": ((5,),()),
        "bae9a21835": ((5,),(2,4)), "78b5523730": ((2,3),(6,)),
        "8f9023c2d6": ((2,3,6),(1,4)), "19ea889230": ((1,3,5),(2,)),
        "5437be4585": ((1,3,5),(2,)),
    },
    "Figure14Judge": {
        "ddf247d85c": ((1,2,7),(5,6)), "ef26010e1a": ((1,2,7),(5,6)),
        "5e9a8f96b9": ((1,),(5,)), "526a501ac1": ((4,),()),
        "dbb4ff7c1": ((3,),()), "53e91eff6b": ((1,2),(3,4,5,6,7)),
        "73165f9c84": ((1,2),(3,4,5,6,7)),
        "41c01f1eeb": ((3,),(4,)), "42a7197bc7": ((3,),(4,)),
        "264c4640aa": ((),()), "a46bd144b9": ((1,3),(2,5)),
        "12182594c1": ((1,),()), "5074b8d35c": ((1,),()),
        "6e2a94c213": ((1,),(2,5)), "2c8cd7870": ((5,),()),
        "9acedaf365": ((),()), "e3190ac3f8": ((2,3,6),(1,4)),
        "727c92ef24": ((),()), "b34b9801c1": ((1,3),(2,)),
    },
}


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    encoded = json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def intervals(row, subset, use_reason):
    counts=row["role_counts"]
    good=row["confirmed_match"] if use_reason else {}
    bad=row["confirmed_mismatch"] if use_reason else {}
    remaining = {r:n-good.get(r,0)-bad.get(r,0) for r,n in counts.items()}
    assert min(remaining.values())>=0
    need=row["matches"]-sum(good.values())
    assert 0<=need<=sum(remaining.values())
    certain=sum(good.get(r,0) for r in subset)
    possible=sum(remaining.get(r,0) for r in subset)
    other=sum(remaining.values())-possible
    return certain+max(0,need-other),certain+min(need,possible)


def aggregate(rows):
    out = {}
    for track in TRACKS:
        cells = rows[track]
        assert len(cells) == 70 and Counter(r["arm"] for r in cells) == dict.fromkeys(ARMS,35)
        result={}
        for role in ("A","B","C","BC"):
            views = {}
            for use_reason,key in ((False,"task_totals_only"),(True,"rationale_conditioned")):
                counts = {}
                for arm in ARMS:
                    bounds = [intervals(r,role,use_reason) for r in cells if r["arm"]==arm]
                    counts[arm] = [sum(r[i] for r in bounds) for i in range(2)]
                l,r = (counts[arm] for arm in ARMS)
                views[key] = dict(arm_bounds=counts, difference=[l[0]-r[1],l[1]-r[0]])
            result[role] = dict(positions=sum(r["role_counts"].get(c,0) for r in cells if r["arm"]=="QAMC" for c in role),
                                **views)
        removed = []
        for i, row in enumerate(cells):
            if row["basis"] != "reason":
                continue
            altered = [r if j != i else {**r, "confirmed_match": {}, "confirmed_mismatch": {}}
                       for j,r in enumerate(cells)]
            left,right = ([sum(intervals(r,"BC",True)[side] for r in altered if r["arm"]==a)
                          for side in range(2)] for a in ARMS)
            removed.append((left[0]-right[1],left[1]-right[0]))
        out[track] = dict(roles=result, annotated_partial=sum(r["basis"]=="reason" for r in cells),
                          unresolved_partial=sum(r["basis"]=="ambiguous" for r in cells),
                          applicable_leave_one_rationale_out=[min(lo for lo,_ in removed),
                                                              max(hi for _,hi in removed)])
    return out


def export(repo):
    run = repo/"runs"/HERE.parent.name/HERE.name
    cards = read(run.parent/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    result = read(run/"private/RESULT.json")["rows"]
    freeze = read(run/"private/FROZEN.json")
    verified={}
    seen = {track:set() for track in TRACKS}
    for (uid,expected), row in zip(freeze["cases"],result,strict=True):
        assert digest(cards[uid]) == expected
        roles, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",
                 cards[uid]["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        assert len(roles)==row["positions"]
        verified[uid] = (roles,row["scores"])
    terminal = {}
    for path in run.glob("Generation*/visible/*/record.json"):
        unit = read(path)["unit"]
        step = int(path.parents[2].name.split("Batch")[0].removeprefix("Generation"))
        key = unit["root_id"],unit["method"]
        if key not in terminal or step > terminal[key][0]:
            terminal[key] = step,path
    rows = {}
    exposure = Counter()
    for track in TRACKS:
        records=[]
        for path in (run/track/"visible").glob("*/record.json"):
            record=read(path)
            unit=record["unit"]
            uid,arm=unit["root_id"],unit["method"]
            assert record["reference_config_sha256"] == freeze["service"] and record["status"]=="OK"
            assert digest(read(path.with_name("request.json"))) == record["request_sha256"]
            roles,scores=verified[uid]
            reply=read(path.with_name("response.json"))["answer"]
            raw=json.loads(reply[reply.index("{"):reply.rindex("}")+1])
            matched,size=map(int,raw["match" if track=="DetailedJudge" else "MICRO"].split("/"))
            assert matched==scores[track][ARMS.index(arm)] and size==len(roles)
            good,bad=(),()
            basis="total"
            if len(set(roles))>1 and 0<matched<size:
                key=path.parent.name[:10].lstrip("0")
                good,bad=EVIDENCE[track][key]
                assert key not in seen[track]
                seen[track].add(key)
                basis="reason" if good or bad else "ambiguous"
            records.append(dict(arm=arm,role_counts=Counter(roles),matches=matched,
                                confirmed_match=Counter(roles[i-1] for i in good),
                                confirmed_mismatch=Counter(roles[i-1] for i in bad),basis=basis))
            if track != "DetailedJudge" or arm != "QAMC" or not set(roles) & {"B","C"}:
                continue
            feasible = [set(correct) for correct in combinations(range(1,size+1),matched)
                        if set(good)<=set(correct) and not set(bad)&set(correct)]
            assert feasible
            sources = cards[uid]["sources"]
            assert len(sources)==size
            _, writer = terminal[uid,arm]
            wire = read(writer.with_name("request.json"))
            assert digest(wire)==read(writer)["request_sha256"]
            for index, role, source in zip(range(1,size+1),roles,sources,strict=True):
                if role=="A" or any(index in row for row in feasible):
                    continue
                text = source["text"]
                escaped = json.dumps(text,ensure_ascii=False)[1:-1]
                visible = any(text in msg["content"] or escaped in msg["content"] for msg in wire["messages"])
                exposure[role+("_visible" if visible else "_absent")] += 1
        assert seen[track]==EVIDENCE[track].keys()
        rows[track]=sorted(records,key=lambda row:json.dumps(row,sort_keys=True))
    return {"rows":rows,"summary":aggregate(rows),
            "detailed_qamc_applicable_misses_by_verbatim_writer_access":exposure}


if __name__ == "__main__":
    if len(sys.argv)==2:
        print(json.dumps(export(Path(sys.argv[1])),indent=2,sort_keys=True))
    else:
        result=read(HERE/"RATIONALE_ROLE_SUMMARY.json")
        assert aggregate(result["rows"])==result["summary"]
        print(json.dumps(result["summary"],indent=2,sort_keys=True))
