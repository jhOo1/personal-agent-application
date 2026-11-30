"""Count original preference positions forwarded to the isolated worker."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path

from solve import BASE, HERE, PRIVATE, RUN, goal, prepare, q, read_object


def audit(asset):
    plan, _ = prepare(asset)
    assert plan == q.read(PRIVATE / "PLAN.json")
    formal = BASE / "rpeval_formal_multi_coverage_v1"
    cases = {r["uid"]:r for r in q.read(formal/"PLAN.json")["cases"]
             if r["independent_confirmation"] is False and r["uid"] in plan["cards"]}
    sources = defaultdict(Counter)
    by_task, records = {}, {}
    for path in (RUN/"Formulate"/"visible").glob("*/record.json"):
        receipt = q.read(path)
        uid = receipt["unit"]["root_id"]
        assert uid not in records
        if receipt["status"] == "OK":
            receipt["answer"] = q.read(path.with_name("response.json"))["answer"]
        records[uid] = receipt
    for uid, card in plan["cards"].items():
        memories = card["inputs"]["history"]
        facts = {f"F{i}":f for i,f in enumerate(card["inputs"]["task"]["facts"])}
        g = goal(read_object(records.get(uid, {"status":"UNISSUED"})), facts, memories)
        state = "SOLVE" if g and g["mode"] == "SOLVE" else "NO_VALID_SOLVE"
        selected = set(g["memory_ids"]) if state=="SOLVE" else set()
        ref = q.read(q.ROOT / cases[uid]["evaluation_path"])
        assert q.sha(json.dumps(ref, ensure_ascii=False, sort_keys=True).encode()) == cases[uid]["evaluation_hash"]
        labels = ref["intent_type"]
        ids = sorted(memories, key=lambda m:int(m.removeprefix("M")))
        per_task = Counter()
        for key, label in zip(ids,labels,strict=True):
            sources[label]["allocated"] += 1
            if key in selected:
                sources[label]["selected"] += 1
                per_task[label] += 1
        by_task[uid] = dict(stratum=card["stratum"], state=state, selected=per_task)
    return dict(by_label=sources, by_task=by_task, new_calls=0,
                limitation="Direct source IDs only. Free text questions and later full-context delivery may carry other history.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("appendix", type=Path)
    out = audit(cli.parse_args().appendix.read_bytes())
    (HERE/"INPUT_AUDIT.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(json.dumps(out["by_label"],sort_keys=True))
