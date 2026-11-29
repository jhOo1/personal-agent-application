"""Check the action review's endpoints against the archived generator inputs."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
base = HERE.parent
bridge = run_path(str(base / "rpe_figure14_grouped_bridge_v1/bridge.py"))
ext = bridge["ext"]
read = bridge["read"]

def verify():
    panel = read(base / "rpe_figure14_grouped_bridge_v1/RESULTS.json")["rows"]
    parent = ext.v41.formal.OUT
    full = {r["uid"]:r for r in read(parent / "RESULT_ROWS.json") if r["method"]==ext.RP}
    ranks = {r["uid"]:r for r in read(parent / "RPR_RANK_FUSION_AUDIT_300.json")["rows"]}
    historical = {r["uid"]:r for r in read(ext.HERE / "RESULTS.json")["rows"]}
    totals = Counter()
    for row in panel:
        uid = row["uid"]
        wire = ext.v41.task_only_request(ext.source_root(full[uid],ranks[uid]))
        assert ext.sha(wire) == historical[uid]["task_only_request_sha256"]
        packet = json.loads(wire["messages"][1]["content"])
        assert packet["source_evidence"] == [] and packet["preference_use_policy"] == []
        totals[row["stratum"]] += 1
        totals["nonempty_current_context" if packet["current_context"] else "empty_current_context"] += 1
        orig = json.loads(full[uid]["actor_request"]["messages"][1]["content"])
        task_text = json.dumps([packet["query"],packet["current_context"]],ensure_ascii=False)
        totals["literal_history_strings_in_current_task"] += sum(m["text"] in task_text for m in orig["source_evidence"])
        totals["nonempty_current_facts" if packet["facts"] else "empty_current_facts"] += 1
    assert len(panel)==96
    return totals

if __name__=="__main__":
    print(json.dumps(verify(),indent=2,sort_keys=True))
