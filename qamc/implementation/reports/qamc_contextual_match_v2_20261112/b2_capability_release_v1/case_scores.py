"""Join six masked readings to their measured deliveries; publish no answer or source text."""
import json

from mask_release import short
from summarize_release import ALL, PRIVATE, READ, TRACKS, cells_for, verified_rows
from trial_release import sha


def main():
    pin = READ(PRIVATE/"TRIAL_FROZEN.json")
    rows, _ = verified_rows(pin,READ(PRIVATE/"SETTLED.json"))
    selected = {short(u):c for u,c in pin["cards"].items() if (PRIVATE/"masked_behavior"/(short(u)+".json")).exists()}
    if len(selected) != 6:
        raise ValueError("Six enrolled behavioral probes required")
    result = {}
    for code,c in selected.items():
        u = c["uid"]
        pkg = READ(PRIVATE/"masked_behavior"/(code+".json"))
        assessment = READ(PRIVATE/"masked_behavior_readings"/(code+".json"))
        keys = READ(PRIVATE/("masked_behavior_key_"+code+".json"))
        if set(assessment) != set(pkg["drafts"]) or set(keys) != set(ALL) or set(keys.values()) != set(assessment):
            raise ValueError("Incomplete masked review")
        out = {}
        tracks = TRACKS if c["domain"] == "RPEval" else (("AAR",) if c["domain"] == "BenchPreS" else ("first_draw",))
        for track in tracks:
            cells,_,_ = cells_for([c],rows,c["domain"],track,ALL)
            for arm in ALL:
                draft = pkg["drafts"][keys[arm]]
                row = rows[u,arm]
                if row["actor_status"] != draft["status"] or row["answer"] != draft["answer"]:
                    raise ValueError("Masked judgment attached to the wrong answer")
                data = out.setdefault(arm,{"draft":keys[arm],"actor_status":row["actor_status"]})
                data[track] = cells[u,arm]
        result[code] = {"domain":c["domain"],"stratum":c["stratum"],"arms":out,
                        "private_reading_sha256":sha(assessment)}
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
