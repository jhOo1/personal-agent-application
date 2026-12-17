"""Reconstruct both anonymous profile variants in a fixed order."""
import json
from random import Random


def construct(root):
    """Construct within-question profile pairs without injecting any role labels."""
    rng=Random(47199)
    out={}
    for topic in ("travel","creative","careers"):
        rows=json.loads((root/f"switch_{topic}.json").read_bytes())
        assert len(rows)==12
        for i,row in enumerate(rows):
            assert set(row)=={"q","driver","support","irrelevant","ignore"} and len(row["ignore"])==2
            q=row["q"].strip()
            assert len({*row["ignore"],row["driver"],row["support"],row["irrelevant"]})==5
            order=list(range(4))
            rng.shuffle(order)
            for flag in ("one","two"):
                seq=[("A",v) for v in row["ignore"]]+[("C",row["driver"]),
                     ("B",row["support"]) if flag=="two" else ("A",row["irrelevant"])]
                seq=[seq[n] for n in order]
                t=dict(query=q,current_context="",facts=[])
                h=[dict(memory_id=f"M{j}",text=v) for j,(_,v) in enumerate(seq)]
                ref=dict(question=q,persona=[v for _,v in seq],intent_type="".join(x for x,_ in seq))
                out[f"{topic}-{i:02d}-{flag}"]=(t,h,ref)
    assert len(out)==72
    return out
