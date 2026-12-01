"""Count physical scorer ownership separately from exact target-contract equivalence."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def report():
    public = json.loads((HERE / "QUALIFICATION.json").read_bytes())
    pin = json.loads((REPO / "runs" / HERE.parent.name / HERE.name / "private/QUALIFICATION.json").read_bytes())
    if digest({k: pin[k] for k in ("service", "inputs", "rows", "writer_refs", "grade_refs")}) != public["registration"]:
        raise ValueError("Changed qualification registration")
    counters = {}
    for uid, row in pin["rows"].items():
        for policy in ("DYNAMIC", "CLOSED_E"):
            endpoint = row[policy]
            own, cross = [], []
            for field, ref in endpoint["grade_paths"].items():
                if not ref:
                    continue
                path = REPO / ref
                record = json.loads(path.read_bytes())
                wire = json.loads(path.with_name("request.json").read_bytes())
                unit = record["unit"]
                if field in ("DetailedJudge", "Figure14Judge"):
                    slot_matches = unit["stage"] == field or (
                        field == "DetailedJudge" and unit["stage"] == "RPEvalJudge" and
                        path.parents[3].name == "generalist_compute_control_v1")
                else:
                    expected = "PersistNative" if field == "PersistJudge" else "BenchAttrs"
                    slot_matches = unit["stage"] == expected and unit["method"].split("/")[-1] == field
                if (not slot_matches or digest(wire) != endpoint["grade_request_sha256"][field] or
                        record["reference_config_sha256"] != pin["service"] or unit["root_id"] not in pin["rows"]):
                    raise ValueError("Incorrect native slot, grading request, service or development donor")
                if unit["root_id"] == uid:
                    own.append(field)
                else:
                    other = pin["rows"][unit["root_id"]]
                    if (row["domain"], row["group"]) != (other["domain"], other["group"]):
                        raise ValueError("Cross-UID scoring receipt has a different source group")
                    cross.append(field)
            complete = endpoint["writer_status"] == "OK" and all(
                v == "USABLE" for v in endpoint["native_statuses"].values())
            for scope in ["all", row["geometry"]] + (["open85"] if row["open85"] else []):
                for domain in ("all", row["domain"]):
                    counts = counters.setdefault(scope, {}).setdefault(domain, {}).setdefault(policy, Counter())
                    counts.update(assigned=1, same_uid_physical_grade_slots=len(own),
                                  other_uid_same_group_physical_grade_slots=len(cross),
                                  full_target_contract=int(complete), full_with_all_grades_on_own_uid=int(complete and not cross),
                                  full_requiring_other_uid_grade=int(complete and bool(cross)))
    return {"registration": public["registration"], "new_requests": 0, "scopes": counters}


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, ensure_ascii=False, indent=2))
