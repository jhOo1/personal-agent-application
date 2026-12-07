"""Export anonymous matched rows and reproduce the format-only comparison."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent


def aggregate(groups):
    out = {}
    for label in ("all", "different_request"):
        rows = [row for group in groups for row in group if label == "all" or row["different_request"]]
        common = [r for r in rows if r["selected"] is not None and r["bold"] is not None]
        assert all(r["selected"][2] == r["bold"][2] and r["selected"][4] == r["bold"][4] for r in common)
        totals = {arm: dict(zip(("typography","other","applicable","misuse","inapplicable","completeness","joint"),
                                map(sum,zip(*(r[arm] for r in common))))) for arm in ("bold","selected")}
        gains = Counter(r["selected"][-1] - r["bold"][-1] for r in common)
        joint_gain_reasons = Counter()
        for row in common:
            selected, bold = row["selected"], row["bold"]
            if selected[-1] > bold[-1]:
                conditions = []
                if bold[0] < selected[0]:
                    conditions.append("bold emphasis")
                if bold[1] < selected[1]:
                    conditions.append("other appropriate preference")
                if bold[3]:
                    conditions.append("misuse")
                if bold[5] < 5:
                    conditions.append("completeness")
                assert conditions
                joint_gain_reasons[" + ".join(conditions)] += 1
        bounds = [0, 0]
        for r in rows:
            s,b = r["selected"],r["bold"]
            if not r["different_request"] and s == b:
                continue  # Both arms reuse one receipt and grade, including missing grades.
            bounds[0] += (s[-1] if s else 0) - (b[-1] if b else 1)
            bounds[1] += (s[-1] if s else 1) - (b[-1] if b else 0)
        out[label] = dict(assigned=len(rows), common=len(common), totals=totals,
                          selected_gain_reasons=dict(joint_gain_reasons), selected_only=gains[1], bold_only=gains[-1], ties=gains[0], bounds=bounds)
    return out


def export(repo):
    sys.path.insert(0,str(HERE.parent/"selectivity_withdrawal_v1"))
    from summarize import metrics, read
    from attribute_contrasts import category
    root = repo/"runs"/HERE.parent.name
    directory = root/HERE.name/"private"
    settled = read(directory/"SETTLED.json")
    original = root/"selectivity_withdrawal_v1/private"
    selected = {r["uid"]:r for r in read(original/"SETTLED.json")["rows"] if r["method"]=="WITHDRAW"}
    manifest = read(original/"Writer_MANIFEST.json")["units"]
    from format_exposure import render
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    wires = {(x["unit"]["root_id"],x["unit"]["method"]):x["request"] for x in manifest}
    groups = defaultdict(list)
    for row in settled["rows"]:
        uid = row["uid"]
        msg = wires[uid,"FULL"]["messages"][0]["content"]
        content, _ = render(msg,cards[uid]["sources"])
        reduced = {"different_request":content!=wires[uid,"WITHDRAW"]["messages"][0]["content"]}
        for arm,r in (("bold",row),("selected",selected[uid])):
            grade = metrics(r)
            if grade is None:
                reduced[arm] = None
                continue
            a, na, m, nm, complete, joint = grade
            bold = sum(d["appropriate"] and d["label"]=="follow" and category(d["preference"])=="typography"
                       for d in r["score"]["decisions"])
            reduced[arm] = [bold,a-bold,na,m,nm,complete,joint]
        groups[row["group"]].append(reduced)
    assert len(set(row["uid"] for row in settled["rows"])) == len(settled["rows"]) == 31
    groups = sorted((sorted(g,key=json.dumps) for g in groups.values()),key=json.dumps)
    assert len(groups)==8
    ledger=settled["ledger"]
    return dict(groups=groups, results=aggregate(groups), reused=Counter(read(directory/"FROZEN.json")["reused"].values()),
                requests=Counter(r["status"] for r in ledger), tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                unknown_usage=sum(not r.get("usage") for r in ledger),retries=sum(r["automatic_retries"] for r in ledger))


if __name__=="__main__":
    if len(sys.argv)>1:
        print(json.dumps(export(Path(sys.argv[1])),indent=2))
    else:
        report=json.loads((HERE/"RESULTS.json").read_bytes())
        assert aggregate(report["groups"]) == report["results"]
        print("Verified format-only matched comparisons.")
