"""Compare per-criterion failures for nine archived deliveries per development letter."""
from collections import defaultdict
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
root=Path(sys.argv[1])/"runs"/here.parent.name
rows=defaultdict(dict)
studies=(here.name,"letter_purpose_fact_window_v1","recipient_move_letter_v1",
         "short_letter_paired_repeat_v1","short_letter_paired_repeat_v1/second_physical")
for study in studies:
    trial=json.loads((root/study/"private/SETTLED.json").read_bytes())
    for row in trial["rows"]:
        arm=row["method"]
        if study=="short_letter_paired_repeat_v1" and not arm.endswith("1"):
            continue
        score=row["score"]
        assert row["actor_status"]=="OK" and score["native_status"]=="OK"
        fields=score["decisions"]
        short,=[d for d in fields if "short, simple" in d["preference"].lower() and d["appropriate"]]
        correct=all((d["label"]=="follow")==d["appropriate"] for d in fields)
        key=(study,arm)
        assert key not in rows[row["uid"]]
        rows[row["uid"]][key]=(short["label"]=="follow",score["task_completeness"]==5,
                               correct and score["task_completeness"]==5,row["answer"])
assert len(rows)==5 and all(len(v)==9 for v in rows.values())
output=[]
for group in rows.values():
    four=[v for (study,arm),v in group.items() if study in studies[:3] and arm!="ORDINARY"]
    assert len(four)==4
    output.append(dict(cross_joint=sum(v[2] for v in four),cross_short=sum(v[0] for v in four),
                       cross_full=sum(v[1] for v in four), nine_joint=sum(v[2] for v in group.values()),
                       nine_short=sum(v[0] for v in group.values()),nine_full=sum(v[1] for v in group.values()),
                       distinct_texts=len({v[3] for v in group.values()})))
print(json.dumps(sorted(output,key=lambda r:tuple(r.values())),indent=2))
