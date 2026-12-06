"""Apply the frozen exception trigger to delivered development answers only."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from insistence_fallback import without_exception


def read(path):
    return json.loads(path.read_bytes())


def run(root):
    cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    source = cards["rpeval/formal_multi_v1/implicit/130"]["group"]
    studies = {
        "fixed_writer": ("qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent"),
        "feasibility": ("feasible_fallback_writer_v1",),
        "scope": ("admitted_alternative_writer_v1",),
        "plan_deletion": ("admitted_plan_ablation_v1",),
        "evidence_planning": ("admitted_evidence_planner_v1",),
    }
    counts = defaultdict(Counter)
    observed, trigger_groups, groups, uids = set(), set(), set(), set()
    for study, folders in studies.items():
        for folder in folders:
            for p in sorted((root/folder).glob("Writer*/visible/*/record.json")):
                rec = read(p)
                uid, arm = (rec["unit"][k] for k in ("root_id","method"))
                if study=="fixed_writer" and arm!="KEEP":
                    continue
                c = cards[uid]
                assert c["partition"]=="development" and c["domain"]=="RPEval"
                key = study, uid, arm
                assert key not in observed
                observed.add(key)
                cell = counts[study+"/"+arm]
                cell["assigned"] += 1
                if rec["status"]!="OK":
                    continue
                wire = read(p.with_name("request.json"))
                digest = sha256(json.dumps(wire,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
                assert digest==rec["request_sha256"]
                packet = json.loads(wire["messages"][1]["content"])
                assert packet["task"]==c["task"]
                answer = read(p.with_name("response.json"))["answer"]
                result = without_exception(answer, packet)
                groups.add(c["group"])
                uids.add(uid)
                cell["delivered"] += 1
                if answer!=result:
                    cell["changed"] += 1
                    cell["origin_group" if c["group"]==source else "other_group"] += 1
                    trigger_groups.add(c["group"])
                    if "--inspect" in sys.argv:
                        import difflib
                        print(uid,study,arm,[(answer[i:j]) for tag,i,j,_,_ in difflib.SequenceMatcher(None,answer,result,autojunk=False).get_opcodes() if tag=="delete"],file=sys.stderr)
    assert {key.split("/")[0] for key in counts}==set(studies)
    return dict(by_writer=dict(counts), tasks=len(uids), groups=len(groups),
                trigger_groups=len(trigger_groups), trigger_groups_outside_origin=len(trigger_groups-{source}))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
