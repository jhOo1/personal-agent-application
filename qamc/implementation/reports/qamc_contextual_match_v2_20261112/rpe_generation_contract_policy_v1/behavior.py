"""Join frozen out-of-component choices to previously masked answer observations."""
from collections import Counter
import sys

from replay import HERE, PANEL, load, write


def audit():
    original = {r["uid"]:r for r in load(PANEL)["rows"]}
    observations = load(HERE.parent/"rpe_generator_behavior_crossover_v1"/"SUMMARY.json")["cases"]
    paths = load(HERE/"PROTECTED_RESULTS.json")["choices"]
    policies = {"common":dict.fromkeys(original,"common"), "figure17":dict.fromkeys(original,"figure17"), **paths}
    result = {}
    for k,policy in policies.items():
        cells = {s:Counter() for s in ("all","A","B","C","full","empty")}
        for r in observations:
            u = r["uid"]
            ref = original[u]
            assert (r["route"],r["group"],r["stratum"]) == (ref["route"],ref["group"],ref["stratum"])
            arm = policy[u]
            for scope in ("all",r["stratum"],r["route"]):
                c = cells[scope]
                c["reviewed"] += 1
                c["determinate"] += r["positions"].get("n",0)
                c["matching"] += r["positions"].get(arm,0)
                c["delivery_"+r["delivery"][arm]] += 1
                c["factuality_"+r["factuality"][arm]] += 1
        result[k] = cells
    return result


if __name__ == "__main__":
    r=audit()
    if sys.argv[1:]==["--write"]:
        write(HERE/"BEHAVIOR.json",r)
    else:
        assert r == load(HERE/"BEHAVIOR.json")
    for arm, row in r.items():
        print(arm,row["all"],[row[s]["matching"] for s in "ABC"])
