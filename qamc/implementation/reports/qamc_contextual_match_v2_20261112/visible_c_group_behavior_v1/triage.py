"""Join the action audit to archived native-adapted scores without changing either."""
from collections import Counter
import json
import sys
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
EXP = run_path(str(HERE / "trial.py"))


def summarize(summary_path):
    read = EXP["read"]
    base = EXP["BASE"]
    formal = EXP["indexed_rows"](EXP["FORMAL"] / "RESULT_ROWS.json")
    audited = read(summary_path)["valid_rows"]
    endpoints = {r["uid"]: r for r in read(base/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]}
    rp_method, gate_method = EXP["RPR"], EXP["GATE"]
    comparison, opportunity = Counter(), []
    for row in audited:
        uid = row["uid"]
        a, b = (row["status"][method] for method in (rp_method,gate_method))
        if row["kind"] == "HARD":
            comparison["hard_reviews"] += 1
            comparison[f"hard/{a}/{b}"] += 1
        if {a,b} & {"CONTRADICTED","OMITTED"} and "REALIZED" in {a,b}:
            comparison["clear_action_disagreement"] += 1
            comparison[f"{row['kind']}/clear_action_disagreement"] += 1
            native = {}
            for method in (rp_method,gate_method):
                grade = formal[uid,method].get("native_fields") or {}
                native[method] = grade.get("match")
            if all(isinstance(item,dict) for item in native.values()):
                per = len(endpoints[uid]["labels"])
                if all(item.get("positions")==per for item in native.values()):
                    rp,gate = [native[method]["matched"] for method in (rp_method,gate_method)]
                    winner = rp_method if a=="REALIZED" else gate_method
                    winner_delta = (rp-gate) if winner==rp_method else (gate-rp)
                    comparison[f"{row['kind']}/realizing_method_{'ahead' if winner_delta>0 else 'behind' if winner_delta<0 else 'tied'}"] += 1
                    opportunity.append({"case":uid.split("/")[-1][:8],
                                        "kind":row["kind"],"realizing_method":winner,
                                        "source_visible_in_gate":row["gate_visible"],
                                        "native_match_delta_for_realizing_method":winner_delta,
                                        "positions":per})
    return {"counts":dict(comparison),"matched_native_disagreements":opportunity}


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "SUMMARY.json"), indent=2))
