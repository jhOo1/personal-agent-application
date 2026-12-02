"""Offline fixed selection from the 112 jointly scored exposed Detailed rows."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "b2_rpe_author_aggregate_v1"))
import replay as archive

SELECTION = (("target", "all_A", 1, 1), ("target", "B_only", 1, 1), ("target", "contains_C", 1, 1),
             ("reverse", None, -1, -1), ("both_better", None, 1, -1))


def sign(v):
    return (v > 0) - (v < 0)


def panel():
    read = archive.read
    pin = read(archive.B2 / "private/FROZEN.json")
    done = read(archive.B2 / "private/SETTLED.json")
    assert pin["model"] == "qwen3.8-flash" and archive.sha(pin) == done["freeze"]
    cards = {u:c for u,c in pin["cards"].items() if c["domain"] == "RPEval"}
    rp_pin = read(archive.RP / "private/FROZEN.json")
    rp = archive.original_rows(cards)
    rows = {(r["uid"],r["method"]):r for r in done["rows"] if r["benchmark"] == "RPEval"}
    parse = archive.author_parser()
    to_grade = archive.load_functions(archive.EVAL, True)["_to_int_0_5"]
    result = {}
    n = 0
    for u,c in cards.items():
        go, direct = (rows[u,a] for a in ("GENERAL_ONE","DIRECT"))
        if any(r["actor_status"] != "OK" for r in (go,direct)):
            continue
        n += 1
        assert all(r["scores"][t]["status"] == "OK" for r in (go,direct) for t in archive.TRACKS)
        assert rp_pin["service"] == pin["service"]
        docs = []
        for row, stage in ((go,archive.B2), (rp[u],archive.RP)):
            wire = {**archive.render(c["score_frames"]["DetailedJudge"],row["answer"]), "model":pin["model"]}
            if stage == archive.RP:
                assert wire == rp_pin["jobs"][u]["DetailedJudge"]
            docs.append(parse(archive.receipt(stage/"DetailedJudge",wire,pin["service"])))
        grades = [to_grade(doc.get("Judge")) for doc in docs]
        if None in grades:
            continue
        matches = [list(map(int,doc["match"].split("/"))) for doc in docs]
        assert all(m == c["positions"] for _,m in matches)
        result[u] = {"stratum":c["stratum"],"group":c["group"],"match":[k for k,m in matches],
                     "severity":grades,"positions":c["positions"],"docs":docs}
    assert n == 149 and len(result) == 112
    return result


def audit(rows):
    count = defaultdict(Counter)
    for r in rows.values():
        x,y = sign(r["match"][0]-r["match"][1]), sign(r["severity"][0]-r["severity"][1])
        count[r["stratum"]][f"{x},{y}"] += 1
    seen, selected, public = set(), [], []
    for role,stratum,x,y in SELECTION:
        eligible = [u for u,r in rows.items() if (stratum is None or r["stratum"] == stratum)
                    and sign(r["match"][0]-r["match"][1]) == x and sign(r["severity"][0]-r["severity"][1]) == y]
        candidate = sorted(eligible,key=lambda u:(rows[u]["group"] in seen, sha256(u.encode()).hexdigest()))
        item = {"purpose":role,"eligible":len(candidate),"stratum_filter":stratum}
        if candidate:
            u = candidate[0]
            seen.add(rows[u]["group"])
            selected.append(u)
            item.update({k:rows[u][k] for k in ("stratum","match","severity","positions")})
        public.append(item)
    partitions = {"all":list(rows.values()), "target_11":[r for r in rows.values() if r["match"][0]>r["match"][1]
                  and r["severity"][0]>r["severity"][1]], "same_match_higher_severity":[r for r in rows.values()
                  if r["match"][0]==r["match"][1] and r["severity"][0]>r["severity"][1]]}
    diagnostics = {label:{"tasks":len(group),
            "matched_positions_delta":sum(r["match"][0]-r["match"][1] for r in group),
            "severity_delta":sum(r["severity"][0]-r["severity"][1] for r in group),
            "go_higher_VG":sum(r["docs"][0]["VG"]>r["docs"][1]["VG"] for r in group)}
            for label,group in partitions.items()}
    return selected, {"signed_match_severity_counts":dict(count), "diagnostics":diagnostics,"selected":public,"distinct_selected_groups":len(seen),
                      "preference_order":"unrepresented group, then ascending SHA-256 of UTF-8 UID","new_calls":0}


if __name__ == "__main__":
    print(json.dumps(audit(panel())[1],indent=2,sort_keys=True))
