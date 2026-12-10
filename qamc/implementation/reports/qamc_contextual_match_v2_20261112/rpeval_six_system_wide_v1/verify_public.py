"""Recompute the six-way comparison from anonymous, position-counted assignments."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ("FULL","RP","DES2GEN","MEMADAPTER","MEMGATE","QAMC")
LABEL = dict(zip(ORDER, ("Full Memory","RP-Reasoner","Des2Gen","MemAdapter","MemGate","QAMC")))


def reconstruct(data):
    assigned = data["rows"]
    assert len(assigned) == 151 and sum(row["n"] for row in assigned) == 820
    assert len({r["group"] for r in assigned}) == 35
    assert tuple(data["arms"]) == ORDER
    for row in assigned:
        assert len(row["scores"]) == len(ORDER)
        assert all(v is None or type(v) is int and 0 <= v <= row["n"] for v in row["scores"])
    def summarize(rows):
        return dict(tasks=len(rows),positions=sum(r["n"] for r in rows),groups=len({r["group"] for r in rows}),
                    scores={a:dict(micro=sum(r["scores"][i] for r in rows),
                                   macro=sum(r["scores"][i] == r["n"] for r in rows))
                            for i,a in enumerate(data["arms"])})
    common=[r for r in assigned if None not in r["scores"]]
    return (summarize(common),
            {s:summarize([r for r in common if r["stratum"]==s]) for s in sorted({r["stratum"] for r in assigned})},
            {a:sum(r["scores"][i] is not None for r in assigned) for i,a in enumerate(data["arms"])})


def missing_bounds(data):
    bounds = {}
    for index, arm in enumerate(ORDER[:-1]):
        low = high = 0
        for row in data["rows"]:
            candidate, other = row["scores"][-1], row["scores"][index]
            n = row["n"]
            low += (candidate if candidate is not None else 0) - (other if other is not None else n)
            high += (candidate if candidate is not None else n) - (other if other is not None else 0)
        bounds[arm] = [low, high]
    return bounds


def verify():
    data = json.loads((HERE/"ANONYMOUS.json").read_bytes())
    result = json.loads((HERE/"RESULT.json").read_bytes())
    combined, slices, coverage = reconstruct(data)
    assert (combined,slices,coverage)==(result["all"],result["strata"],result["graded"])
    assert missing_bounds(data) == json.loads((HERE/"MICRO_BOUNDS.json").read_bytes())
    return combined


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
