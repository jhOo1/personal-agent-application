"""Export only grouped numeric outcomes from the exposed 16-assignment transfer."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def export(source, runs):
    tasks = read(source / "PUBLIC_TASKS.json")
    if len(tasks) != 16 or any("/reserve_dev_v1/" not in u for u in tasks):
        raise ValueError("Unexpected development panel")
    labels = {r["uid"]:r["author_label"] for r in read(source / "RESULT_ROWS.json")}
    def grades(name, field):
        return {(u,a):v for u,a,v in read(runs / name / "private/SETTLED.json")[field]}
    system = grades("single_development_frozen_system_v2","scores")
    exposure = grades("single_writer_exposure_v1","grades")
    decisions = {(u,a):v for u,a,v in read(runs / "single_delegated_choice_v1/private/CHOICES.json")}
    groups = {}
    for u,t in tasks.items():
        key = json.dumps([t[k] for k in ("query","current_context","fixed_facts")],sort_keys=True)
        groups.setdefault(key,[]).append(dict(label=labels[u], qamc=system[u,"QAMC"], rp=system.get((u,"RP")),
            empty=exposure[u,"EMPTY"], keep=exposure[u,"KEEP"], task_open=int(decisions[u,"TASK"]=="KEEP"),
            record_open=int(decisions[u,"RECORD"]=="KEEP")))
    return sorted([sorted(g,key=lambda r:json.dumps(r,sort_keys=True)) for g in groups.values()],
                  key=lambda g:json.dumps(g,sort_keys=True))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("development",type=Path)
    p.add_argument("runs",type=Path)
    a=p.parse_args()
    print(json.dumps(export(a.development,a.runs),indent=2))
