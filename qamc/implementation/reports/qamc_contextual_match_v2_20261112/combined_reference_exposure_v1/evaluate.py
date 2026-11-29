"""Read source-checked deployed endpoints and pair each decision with external grades."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
policy = run_path(str(HERE/"policy.py"))
sys.path.insert(0,str(BASE/"roster_exposure_v1"))
from replay import read, run


def main(root):
    results = run(root,policy["routes"])
    original = {}
    for path in (root/"reports"/BASE.name/"persist_author_controls_v2/waves").glob("*.json"):
        for r in read(path)["rows"]:
            if r["method"] == "PB_RUBRIC":
                prefix=r["uid"].split("/")[-1][:8]
                assert prefix not in original
                original[prefix]=r["view"]
    groups={}
    for cohort in ("replication","complement"):
        data=read(BASE/f"persist_memgate_utility_{cohort}_v1/SUMMARY.json")["rows"]
        assert groups.keys().isdisjoint(data.keys())
        groups.update(data)
    assert len(groups)==18
    # Post-hoc comparator uses a previously frozen operational router and its recorded decisions.
    breadth = set(read(BASE/"persist_query_requested_open_v1/SUMMARY.json")["utility_changed"])
    assert len(breadth)==13 and breadth <= groups.keys()
    outcomes, changed = {}, []
    for uid,row in sorted(groups.items()):
        view=original[uid]
        args=view["query"],view["original_memory_texts"]
        broad,combined=policy["routes"](*args)
        named=policy["named"](*args)[1]
        roster=policy["roster"](*args)[1]
        assert named==row["named"]
        decisions=dict(SELECTED=False,FULL=True,archived_breadth=uid in breadth,named=named,roster=roster,broad=broad,combined=combined)
        for arm,opened in decisions.items():
            for j in ("GPT","Qwen"):
                score=row["controls"]["FULL" if opened else "SELECTED"][j]
                ext=row["external_fresh"][j]
                kind="unknown" if None in (score,ext) else "tie" if (score==3)==(ext==3) else "win" if score==3 else "loss"
                outcomes.setdefault(j+"/"+arm,Counter())[kind]+=1
        if combined:
            changed.append(dict(prefix=uid,named=named,roster=roster,controls=row["controls"],external=row["external_fresh"]))
    return dict(replay=results,external=outcomes,combined_opened=changed)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("research_checkout",type=Path)
    print(json.dumps(main(p.parse_args().research_checkout),sort_keys=True,indent=2))
