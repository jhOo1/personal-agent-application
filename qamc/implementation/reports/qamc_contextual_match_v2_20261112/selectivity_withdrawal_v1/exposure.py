"""Validate actual outgoing paired writer messages, then join archived labels offline."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_bytes())


def audit(repo):
    base = repo/"reports"/HERE.parent.name
    root = repo/"runs"/HERE.parent.name
    units = read(root/HERE.name/"private/Writer_MANIFEST.json")["units"]
    wires = defaultdict(dict)
    for item in units:
        unit = item["unit"]
        wires[unit["root_id"]][unit["method"]] = item["request"]
    output = Counter()
    for row in read(base/"paper_baseline_validation_156_v1/RESULT_ROWS.json"):
        u = row["uid"]
        if row["method"] != "GEPA_SELECTED_BOUNDS" or u not in wires:
            continue
        a,b = (wires[u][arm] for arm in ("FULL","WITHDRAW"))
        assert {k:v for k,v in a.items() if k!="messages"} == {k:v for k,v in b.items() if k!="messages"}
        def lines(w):
            message, = w["messages"]
            assert message["role"]=="user"
            return message["content"].splitlines(keepends=True)
        full, withdraw = lines(a), lines(b)
        decisions = row["score"]["decisions"]
        removed = set()
        for decision in decisions:
            source = decision["preference"]
            assert sum(line.rstrip("\r\n")==source for line in full)==1
            visible = any(line.rstrip("\r\n")==source for line in withdraw)
            if not visible:
                removed.add(source)
            output[("retained_" if visible else "removed_")+("appropriate" if decision["appropriate"] else "inappropriate")] += 1
        difference = Counter(full) - Counter(withdraw)
        assert [line for line in full if line not in difference] == withdraw
        removed_text = {line.rstrip("\r\n") for line in difference}
        assert removed <= removed_text and all(n==1 for n in difference.values())
        output["removed_outside_scored_attributes"] += len(removed_text-removed)
        output["letters"] += 1
    assert output["letters"]==len(wires)==31
    return output


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
