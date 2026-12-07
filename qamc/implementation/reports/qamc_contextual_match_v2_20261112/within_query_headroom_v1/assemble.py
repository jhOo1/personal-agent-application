"""Measure endpoint reversals across different histories of the same visible task."""
import json
import sys
from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path

here = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    league = run_path(str(here.parent / "integrated_external_league_v1/league.py"))

def compare(method):
    groups = defaultdict(lambda: defaultdict(list))
    for uid, methods in league["paired_rows"].items():
        card = league["cards"][uid]
        task = json.dumps(card["task"], sort_keys=True)
        history = json.dumps(card["sources"], sort_keys=True)
        if method == "query_only":
            narrow = league["narrow"]
            family = narrow["families"][task]
            index = narrow["histories"][json.dumps([card["task"], card["sources"]], sort_keys=True)]
            other = narrow["indexed"][family, index]["scores"]["empty"]
        else:
            other = methods[method]
        if None in other:
            continue
        groups[task][history].append(tuple(a-b for a,b in zip(other, methods["integrated"], strict=True)))
    recurring = [[tuple(sum(axis) for axis in zip(*duplicates, strict=True))
                  for duplicates in histories.values()]
                 for histories in groups.values() if len(histories) >= 2]
    def reversal(rows):
        return any(min(row)>0 for row in rows) and any(max(row)<0 for row in rows)
    if method == "rp" and "--inspect" in sys.argv:
        for task, histories in groups.items():
            rows = [tuple(map(sum, zip(*v))) for v in histories.values()]
            if reversal(rows):
                print(json.loads(task)["query"][:95],rows,file=sys.stderr)
    out = dict(paired_assignments=sum(len(v) for g in groups.values() for v in g.values()), distinct_tasks=len(groups),
               repeated_tasks=len(recurring), distinct_histories_in_repeated_tasks=sum(map(len,recurring)),
               assignments_in_repeated_tasks=sum(len(v) for g in groups.values() if len(g)>=2 for v in g.values()),
               strict_two_template_reversals=sum(map(reversal,recurring)))
    for j, template in enumerate(("detailed","figure14")):
        per_history = sum(max(0,row[j]) for rows in recurring for row in rows)
        per_task = sum(max(0,sum(row[j] for row in rows)) for rows in recurring)
        out[template] = dict(query_oracle_gain=per_task, history_oracle_gain=per_history,
                             within_query_headroom=per_history-per_task)
    return out

print(json.dumps({method: compare(method) for method in ("rp","ipec_fig17","query_only")}, indent=2))
