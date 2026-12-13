"""Offline integrity checks and per-question counts for the paired experiment."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analyze import GRADERS, ARMS, complete, joint_suit


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def verify(rows, path):
    assert len({r["row"] for r in rows}) == len(rows) == 47
    with ZipFile(path) as z:
        data = json.loads(z.read("RPEval-0f8bce80a03e6b86426485264b14ae7de49cc8f9/"
                                 "benchmark_dataset/explicit_preference/multi_testset.json"))
    assert len(data) == 150
    questions = {}
    for i in sorted(range(len(data)), key=lambda i: digest(["link-v1",i])):
        r = data[i]
        if "A" in r["intent_type"] and set(r["intent_type"]) != {"A"}:
            questions.setdefault(r["question"], i)
    assert len(questions) == 47
    order = sorted(questions.values(),key=lambda i:digest(["cross-v1",i]))
    pilot = {i for g in ("AB","AC","ABC") for i in
             [i for i in order if set(data[i]["intent_type"])==set(g)][:4]}
    assert len(pilot) == 12
    print("Pilot complete", sum(all(complete(r,k,m) for k in ("qamc","writer","withheld") for m in GRADERS)
                               for r in rows if r["row"] in pilot))
    assert {r["row"] for r in rows} == set(questions.values())
    n_subset = 0
    frozen = {r["row"]:r for r in json.loads((HERE.parent/"role_composition_v1/outcomes.json").read_bytes())}
    for row in rows:
        i = row["row"]
        r, t = data[i], row["roles"]
        assert r["intent_type"] == t
        alt = min((j for j,x in enumerate(data) if x["question"]==r["question"] and set(x["intent_type"])=={"A"}),
                  key=lambda j:digest(["paired-v1",i,j]))
        assert row["alt"] == alt
        other = set(data[alt]["persona"])
        assert not other.intersection(f for f,y in zip(r["persona"],t) if y!="A")
        n_subset += other=={f for f,y in zip(r["persona"],t) if y=="A"}
        seen = {}
        for k in ARMS:
            a = row["arms"][k]
            if k in ("empty","applicable","full"):
                assert a == frozen[i]["arms"][k]
            for m in GRADERS:
                s = a[m]
                if s is None:
                    continue
                assert a["sha256"] and len(s)==len(t) and set(s)<={"0","1"}
                assert seen.setdefault((m,a["sha256"]),s)==s
        if row["qamc"].get("changed") is False:
            assert row["arms"]["writer"] == row["arms"]["withheld"]
    print("Alternative profile equals the Ignore subset", n_subset)
    print("Joint suitability coverage",sum(joint_suit(r,GRADERS) for r in rows))
    print("Descriptive breakdown by presence of a Drive item (questions, changed, agreed wins)")
    for has_drive in [False, True]:
        sub=[r for r in rows if ("C" in r["roles"])==has_drive]
        print(has_drive, len(sub), sum(r["qamc"]["changed"] for r in sub),
              sum(all(r["arms"]["writer"]["orig"][m]=="1" and
                      r["arms"]["withheld"]["orig"][m]=="0" for m in GRADERS) for r in sub))
    print("Double-ablation outputs different from QAMC",
          sum(r["arms"]["double"]["sha256"]!=r["arms"]["writer"]["sha256"] for r in rows))
    for arm in ["qamc","double"]:
        print(arm,Counter(k for r in rows for k in r[arm]["statuses"].values()))


if __name__ == "__main__":
    path = Path(sys.argv[2]) if len(sys.argv)>2 else HERE / "outcomes.json"
    verify(json.loads(path.read_bytes()),sys.argv[1])
