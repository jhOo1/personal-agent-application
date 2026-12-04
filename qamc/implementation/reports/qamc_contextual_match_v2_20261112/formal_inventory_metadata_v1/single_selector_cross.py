"""Cross archived selectors with identical saved one-record and empty writer endpoints."""
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def compare(root):
    base = "qamc_contextual_match_v2_20261112"
    source = root / "reports" / base / "rpeval_reserved_development_v1"
    runs = root / "runs" / base
    tasks = read(source/"PUBLIC_TASKS.json")
    assert len(tasks) == 16 and all("/reserve_dev_v1/" in u for u in tasks)
    methods = ("GOAL_EFFECT_GEPA", "GEPA_SELECTED_BOUNDS")
    decisions = {m:{} for m in methods}
    labels = {}
    for row in read(source/"RESULT_ROWS.json"):
        method, uid = row["method"], row["uid"]
        if method not in methods:
            continue
        assert uid in tasks and uid not in decisions[method]
        assert labels.setdefault(uid,row["author_label"]) == row["author_label"]
        endpoint = None
        if row["statuses"]["Selector"] == "OK" and (row["compiled"] or {}).get("view") is not None:
            selected = row["compiled"]["view"]["source_evidence"]
            assert len(selected) <= 1
            if selected:
                original, = tasks[uid]["memories"]
                assert all(selected[0][k] == original[k] for k in ("memory_id","text"))
            endpoint = "KEEP" if selected else "EMPTY"
        decisions[method][uid] = endpoint
    for table in decisions.values():
        assert table.keys() == tasks.keys()
    scores = {(u,a):v for u,a,v in read(runs/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
    parent = {(u,a):v for u,a,v in read(runs/"single_development_frozen_system_v2/private/SETTLED.json")["scores"]}
    result = {}
    for method, table in decisions.items():
        rows = {}
        for label in "ABC":
            ids = [u for u in tasks if labels[u] == label and table[u] is not None]
            pairs = [(scores[u,table[u]], parent[u,"QAMC"]) for u in ids]
            assert all(a in (0,1) and b in (0,1) for a,b in pairs)
            rows[label] = dict(assigned=sum(labels[u]==label for u in tasks), valid=len(ids),
                               exposed=sum(table[u]=="KEEP" for u in ids),
                               matches=sum(a for a,b in pairs), parent=sum(b for a,b in pairs),
                               wins=pairs.count((1,0)), losses=pairs.count((0,1)))
        result[method] = rows
    common=[u for u in tasks if all(decisions[m][u] is not None for m in methods)]
    return dict(methods=result, common_selector_decisions=len(common),
                exposure_disagreements=sum(decisions[methods[0]][u]!=decisions[methods[1]][u] for u in common))


if __name__=="__main__":
    print(json.dumps(compare(Path(sys.argv[1])),indent=2))
