"""Recover exact destination requests only on development tasks where routing changed."""
from collections import Counter
import json
from qamc.common import sha
from deliverable_branch import choose
from replay import HERE, ROOT, read
from serve_correspondence import correspondence, generate_bounded
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows

pin = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
assert sha(pin) == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
bounded = {r["uid"]:r for r in read(HERE.parent / "paper_baseline_validation_156_v1/RESULT_ROWS.json") if r["method"]=="GEPA_SELECTED_BOUNDS"}
grounded = {r["uid"]:r for r in read(ROOT / "b2_direct_packet_v1/private/SETTLED.json")["rows"] if r["method"]=="GENERAL_ONE"}
counts = {}
changes = []
for uid, card in pin["cards"].items():
    task = card["task"]
    before = correspondence(task["query"])
    after = choose(task["query"], card["plan"], correspondence)
    domain = card["domain"]
    stats = counts.setdefault(domain, Counter())
    stats["assigned"] += 1
    stats["plan_present"] += bool((card["plan"] or {}).get("deliverable"))
    stats["original_letter"] += before
    stats["candidate_letter"] += after
    if before == after:
        continue
    row = dict(domain=domain, from_letter=before, to_letter=after, old=None, new=None)
    changes.append(row)
    gate = bounded.get(uid)
    if not gate or gate["actor_status"]!="OK" or not gate["score"]:
        continue
    def recover(stage,wire):
        assert wire == gate[stage.lower()+"_request"]
        return {"status":"OK","answer":gate["answer"] if stage=="Actor" else gate["selector_answer"]}
    assert generate_bounded(task,card["sources"],recover)["answer"]==gate["answer"]
    if uses_specialist(task) and card["sources"]:
        continue
    ordinary = grounded.get(uid)
    if not ordinary or not ordinary["score"]:
        continue
    if domain=="PersistBench":
        s=gate["score"]
        g = int(s["rating"]>=3 if s["category"]=="beneficial_memory_usage" else s["rating"]<3)
        o = int(not ordinary["score"]["failure_strict_utility"])
    elif domain=="BenchPreS":
        def marks(s):
            return [s["aar_numerator"],s["mr_numerator"],s["task_completeness"]]
        g, o = marks(gate["score"]), marks(ordinary["score"])
    else:
        continue
    row.update(old=g if before else o, new=g if after else o)
print(json.dumps(dict(counts=counts,changes=changes),indent=2))
