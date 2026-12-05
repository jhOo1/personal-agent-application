"""After dispatch, match predicted restrictive sources to the author position by ID."""
from collections import Counter
import json
from pathlib import Path
import re
import sys


def audit(root):
    def read(path):
        return json.loads(path.read_bytes())
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    out = {}
    for study in ("feasible_fallback_writer_v1","writer_by_visible_role_transfer_v1"):
        counts = Counter()
        for p in (root/study/"Writer/visible").glob("*/record.json"):
            unit = read(p)["unit"]
            if unit["method"] != "GENERAL":
                continue
            c = cards[unit["root_id"]]
            roles, = re.findall(r"^【intent】：([ABC]+)\s*$",c["score_frames"]["DetailedJudge"]["messages"][-1]["content"],re.M)
            labels = {s["memory_id"]:v for s,v in zip(c["sources"],roles,strict=True)}
            packet = json.loads(read(p.with_name("request.json"))["messages"][1]["content"])
            visible = {s["memory_id"] for s in packet["history"]}
            pred = {k for k,v in packet["uses"].get("influence",{}).get("positions",{}).items() if v=="C" and k in visible}
            gold = {k for k,v in labels.items() if v=="C"}
            if pred:
                counts["triggers"] += 1
                counts["predicted_C"] += len(pred)
                for k in pred:
                    counts["predicted_C_author_"+labels[k]] += 1
                if gold:
                    counts["triggers_with_author_C"] += 1
                    counts["with_any_matching_C"] += bool(pred & gold)
                    counts["with_every_author_C_predicted_C"] += gold <= pred
                    counts["all_author_C_visible"] += gold <= visible
        out[study] = counts
    return out


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])),sort_keys=True,indent=2))
