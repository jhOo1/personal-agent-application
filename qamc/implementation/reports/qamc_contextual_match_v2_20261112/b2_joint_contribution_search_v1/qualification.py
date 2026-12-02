"""Construct all four request variants without reading final answers, native scores or the new external run."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and "JOINT_QUALIFICATION_ENV" not in os.environ:
    # Reuse the exact parent import paths without invoking its trial/registration.
    original = HERE.parent / "b2_direct_packet_v1/trial.sh"
    launcher = original.read_text()
    line = 'script="$1/trial.py"'
    if launcher.count(line) != 1:
        raise ValueError("Unexpected General-One launcher")
    os.environ["JOINT_QUALIFICATION_ENV"] = "1"
    os.execvp("bash", ["bash", "-c", launcher.replace(line, 'script="$1/../b2_joint_contribution_search_v1/qualification.py"'),
                       str(original)])

from closure_comparators import offline
from joint_contribution_policy import candidates
from wide_development import READ, ROOT, sha

PARENT = ROOT / "b2_direct_packet_v1/private"
PARENT_DIGEST = "0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e"


def run():
    import sqlite3

    sys.addaudithook(offline)
    frozen = READ(PARENT / "FROZEN.json")
    if sha(frozen) != PARENT_DIGEST:
        raise ValueError("Wrong exposed roster")
    with sqlite3.connect(":memory:") as db:
        origins = db.execute("""SELECT value->>0, value->>4 FROM json_each(?,'$.physical_origins.PacketWriter')
                                WHERE value->>1='GENERAL_ONE'""", ((PARENT / "SETTLED.json").read_bytes(),)).fetchall()
    wires = {sha(item["request"]): item["request"] for item in READ(PARENT / "PacketWriter_MANIFEST.json")["units"]}
    if len(origins) != 216 or len(set(dict(origins)) & set(frozen["cards"])) != 216:
        raise ValueError("Missing or duplicate original writer assignment")
    summaries, groups, removed, strata = Counter(), defaultdict(set), Counter(), defaultdict(Counter)
    variant_digests = set()
    for uid, h in origins:
        wire = wires[h]
        trial = candidates(wire)
        if trial["BASE"] != wire:
            raise ValueError("Base writer changed")
        if trial["BUDGET"] == wire:
            if any(w != wire for w in trial.values()):
                raise ValueError("Changed an untriggered writer")
            continue
        if len({sha(w) for w in trial.values()}) != 4:
            raise ValueError("Four logical factors collapsed within a triggered task")
        for arm, w in trial.items():
            if {k:v for k,v in wire.items() if k != "messages"} != {k:v for k,v in w.items() if k != "messages"}:
                raise ValueError("Generation settings changed")
            if arm != "BASE":
                variant_digests.add(sha(w))
        if (wire["messages"][1:] != trial["COMPACT"]["messages"][1:] or
            trial["BUDGET"]["messages"][1:] != trial["JOINT"]["messages"][1:] or
            wire["messages"][0] != trial["BUDGET"]["messages"][0] or
            trial["COMPACT"]["messages"][0] != trial["JOINT"]["messages"][0]):
            raise ValueError("Counterfactual pairs differ outside their registered factor")
        a, b = [json.loads(trial[k]["messages"][1]["content"]) for k in ("BASE", "BUDGET")]
        before, after = [{r["memory_id"] for r in packet["history"]} for packet in (a,b)]
        lost = before - after
        if (not lost or [r for r in a["history"] if r["memory_id"] not in lost] != b["history"] or
            a["task"] != b["task"] or a["task_expert"] != b["task_expert"] or
            any(a["uses"].get(k) != b["uses"].get(k) for k in ("grounding", "expression")) or
            any(a["uses"]["influence"]["positions"].get(s) != "B" for s in lost) or
            lost.intersection(set(a["uses"].get("grounding", ())) | set(a["uses"].get("expression", {})))):
            raise ValueError("Changed protected content or source order")
        card = frozen["cards"][uid]
        d = card["domain"]
        summaries[d] += 1
        groups[d].add(card["group"])
        strata[d][card["stratum"]] += 1
        removed[d] += len(lost)
    return {"parent": PARENT_DIGEST, "assigned": len(origins), "triggered": summaries, "off_trigger": 216-sum(summaries.values()),
            "triggered_groups": {d:len(v) for d,v in groups.items()}, "offline_strata":strata,
            "removed_source_positions": removed, "distinct_changed_wires":len(variant_digests),
            "changed_wires_matching_this_parent_manifest":len(variant_digests.intersection(wires)),
            "external_new_answers_read":0, "new_requests":0}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
