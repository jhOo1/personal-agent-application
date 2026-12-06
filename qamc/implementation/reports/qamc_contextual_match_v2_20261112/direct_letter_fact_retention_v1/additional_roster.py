"""Count additional exposed repeat-cohort tasks with the original writer and brevity trigger."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from replay import BASE

def inventory(repo):
    root = repo/"runs"/BASE
    read = lambda p: json.loads(p.read_bytes())
    repeat = read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    wide = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    typical = set(read(root/"b2_typical_unrun_v1/private/panel.json")["uids"])
    cases = {c["uid"]:c for c in repeat["cases"]}
    parts = Counter(wide[u]["partition"] if u in wide else "outside" for u in cases)
    groups = {c["analysis_group_id"] for u,c in cases.items() if u in wide and wide[u]["partition"]=="development"}
    reserved = {c["analysis_group_id"] for u,c in cases.items() if u in wide and wide[u]["partition"]=="phase_check"}
    assert groups.isdisjoint(reserved)
    extra = {u for u,c in cases.items() if u not in wide and u not in typical and
             c["analysis_group_id"] in groups and not c["independent_confirmation"]}
    wires = [j for j in repeat["generation"].values() if j["unit"]["root_id"] in extra and
             j["unit"]["method"]=="GEPA_SELECTED_BOUNDS" and j["unit"]["replicate"]==0]
    cue = re.compile(r"\b(concise|brief|brevity|simple|succinct)\b", re.I)
    flagged = set()
    for j in wires:
        msg, = [m["content"] for m in j["request"]["messages"] if m["role"]=="user"]
        if any(cue.search(g["use_instruction"]) for g in json.loads(msg).get("selected_memory_use_guidance",[])):
            flagged.add(j["unit"]["root_id"])
    return dict(repeat_tasks=len(cases), partitions=parts, additional_in_development_profiles=len(extra),
                additional_with_gate_wire=len(wires), additional_triggered=len(flagged),
                new_profiles_among_triggered=len({cases[u]["analysis_group_id"] for u in flagged}-groups))

if __name__=="__main__":
    print(json.dumps(inventory(Path(sys.argv[1])),indent=2))
