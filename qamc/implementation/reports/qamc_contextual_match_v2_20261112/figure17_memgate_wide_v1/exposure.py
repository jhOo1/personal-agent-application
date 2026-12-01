"""Join frozen, visible evidence to author labels for analysis only."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha


HERE = Path(__file__).resolve().parent
summary = run_path(str(HERE / "summarize.py"))
RUN, ROOT, READ = (summary[k] for k in ("RUN", "ROOT", "read"))
FORMAL = HERE.parent / "rpeval_formal_multi_coverage_v1"
MEMGATE = RUN.with_name("rpe_memgate_matched_actor_v1") / "PREFLIGHT_PRIVATE.json"


def build():
    panel = READ(RUN / "private" / "FROZEN.json")["cards"]
    gate_plan = READ(MEMGATE)
    gate = gate_plan["selection"]
    if sha(gate) != gate_plan["pins"]["selection_sha256"]:
        raise ValueError("Published-selector snapshot digest changed")
    exposed = {r["uid"]: r for r in READ(FORMAL / "PLAN.json")["cases"]
               if r["uid"] in panel and r["independent_confirmation"] is False}
    assert exposed.keys() == panel.keys()
    source_requests = {r["uid"]: r["actor_request"] for r in READ(FORMAL / "RESULT_ROWS.json")
                       if r["method"] == "RPR_PAPER_FULL" and r["uid"] in exposed}
    groups = ("all", "A", "B", "C", "open", "closed")
    result = {group: {arm: {label: Counter() for label in "ABC"} for arm in summary["ARMS"]}
              for group in groups}
    for uid, case in panel.items():
        author = READ(ROOT / exposed[uid]["evaluation_path"])["intent_type"]
        request = json.loads(source_requests[uid]["messages"][-1]["content"])
        policies = request["preference_use_policy"]
        assert len(author) == len(policies) == case["positions"]
        candidates = {p["memory_id"] for p in policies}
        selected = set(gate[uid]["kept"])
        old_wire = gate_plan["requests"][gate[uid]["request_sha256"]]
        expected = {**request, **{k: [item for item in request[k] if item["memory_id"] in selected]
                                 for k in ("source_evidence", "preference_use_policy")}}
        if (sha(old_wire) != gate[uid]["request_sha256"]
                or json.loads(old_wire["messages"][-1]["content"]) != expected):
            raise ValueError("Published-selector snapshot was compiled against different inputs")
        included = {"NATIVE": candidates if case["history_open"] else set(),
                    "MEMGATE": selected, "FULL": candidates}
        for arm, visible in included.items():
            assert visible <= candidates
            for policy, gold in zip(policies, author):
                seen = policy["memory_id"] in visible
                for group in ("all", case["stratum"], "open" if case["history_open"] else "closed"):
                    stats = result[group][arm][gold]
                    stats.update(total=1, visible=int(seen))
                    if seen:
                        stats["inferred_" + policy["policy"]] += 1
    return result


if __name__ == "__main__":
    print(json.dumps(build(), sort_keys=True, indent=2))
