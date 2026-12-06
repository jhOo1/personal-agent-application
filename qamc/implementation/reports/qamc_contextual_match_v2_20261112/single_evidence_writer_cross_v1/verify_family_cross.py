"""Recompute Match and count distinct task families contributing to exposure effects."""
from collections import Counter
import json
from pathlib import Path


def verify():
    directory=Path(__file__).resolve().parent
    read=lambda name: json.loads((directory/name).read_bytes())
    families=read("ANONYMOUS_FAMILIES.json")
    strict=read("RESULTS.json")["roles"]
    boolean=read("AUTHOR_MATCH.json")
    cells={f"{w}_{e}" for w in ("native","rp") for e in ("deployed_exposure","full")}
    assert len(families)==8 and all(len(pair)==2 for pair in families)
    effects={}
    for role in ("all","A","B","C"):
        sums=Counter()
        complete=Counter()
        complete_n=0
        directions=Counter()
        for pair in families:
            assert pair[0]["role"]==pair[1]["role"]
            if role not in ("all",pair[0]["role"]):
                continue
            delta=Counter()
            for row in pair:
                score=row["match"]
                assert set(score)==cells and all(type(v) is int and v in (0,1) for v in score.values())
                assert set(row["incomplete"])<=cells
                sums.update(score)
                if not row["incomplete"]:
                    complete.update(score)
                    complete_n+=1
                for w in ("native","rp"):
                    delta[w]+=score[w+"_full"]-score[w+"_deployed_exposure"]
            signs=tuple((delta[w]>0)-(delta[w]<0) for w in ("native","rp"))
            directions[str(signs)]+=1
        assert dict(sums)==boolean["match"][role]
        assert complete_n==strict[role]["complete"]
        assert dict(complete)=={c:strict[role]["common_match"][c] for c in cells}
        effects[role]=dict(sorted(directions.items()))
    return effects


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
