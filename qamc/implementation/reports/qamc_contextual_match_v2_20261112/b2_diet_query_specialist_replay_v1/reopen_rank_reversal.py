"""Replay the preregistered reader disagreement rule on the exposed panel."""
import json
from runpy import run_path

from replay import HERE, ROOT, read
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows


def summarize(rows, arm, track):
    common = [(r["scores"]["old"][track], r["scores"]["rp" if r[arm] else "old"][track])
              for r in rows]
    paired = [(a, b) for a, b in common if a is not None and b is not None]
    return dict(paired=len(paired), missing=len(rows)-len(paired),
                anchor=sum(a for a,b in paired), candidate=sum(b for a,b in paired),
                wins=sum(b>a for a,b in paired), losses=sum(b<a for a,b in paired))


def main():
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    portable = read(HERE/"QWEN_WRITER_CORRECTION.json")["rows"]
    assigned = sorted(assigned_rows(), key=lambda r:(r["family"],r["inputs"],r["stratum"]))
    assert len(assigned)==len(portable)==151
    rp = run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](
        {row["uid"] for row in assigned})
    rows = []
    discovery = set()
    for row, p in zip(assigned, portable, strict=True):
        assert (row["family"],row["inputs"],row["stratum"],row["positions"]) == (
            p["task"],p["task_history"],p["stratum"],p["positions"])
        uid = row["uid"]
        c = cards[uid]
        if uid.split("/")[-2:] in (["implicit","115"], ["implicit","117"]):
            discovery.add(p["group"])
        ranks = rp[uid]["aggregation"]
        assert len(ranks)==len(c["sources"])
        orders = [(a["ipe_order"], a["mle_order"]) for a in ranks]
        assert all(sorted(x)==list("ABC") for pair in orders for x in pair)
        eligible = bool(c["sources"]) and uses_specialist(c["task"]) and not row["cut"] and not any(
            i.startswith("C") for i,m in orders)
        rows.append(dict(**p, eligible=eligible, reversal=eligible and ("BCA","CBA") in orders,
                         broad=eligible and any(m.startswith("C") for i,m in orders)))
    assert len(discovery)==1
    result = {"triggered_rows":[dict(group=r["group"],task=r["task"],stratum=r["stratum"],
        frozen=r["scores"]["old"],rp=r["scores"]["rp"]) for r in rows if r["reversal"]],
        "extra_reader_calls_per_arm":sum(r["eligible"] for r in rows)}
    for label, subset in [("all",rows),("outside_discovery",[r for r in rows if r["group"] not in discovery]),
                          *((s,[r for r in rows if r["stratum"]==s]) for s in ("all_A","B_only","contains_C"))]:
        result[label] = {}
        for arm in ("reversal","broad"):
            selected = [r for r in subset if r[arm]]
            result[label][arm] = dict(tasks=len(subset), triggered=len(selected),
                triggered_groups=len({r["group"] for r in selected}),
                tracks=[summarize(subset,arm,i) for i in (0,1)])
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
