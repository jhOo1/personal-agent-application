"""Verify the six private review assignments without exposing inputs, answers, labels or identities."""
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2] / "runs" / HERE.parent.name
PRIVATE = BASE / HERE.name / "private"

def read(path):
    return json.loads(path.read_bytes())


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    p = read(PRIVATE / "DELIVERED_PACKET_INVENTORY.json")
    mapping = read(PRIVATE / "QUALIFIED_CASES.json")
    obs = read(PRIVATE / "BASELINE_OBSERVATIONS.json")
    original = read(BASE / "b2_open_writer_contract_v1/private/TRIAL_FROZEN.json")
    if (sha(p) != mapping["inventory_sha256"] or sha(mapping) != obs["qualified_cases_sha256"]
            or sha(original) != p["parent"] or sha(obs) != "61e06f99f29686970523c1a2dcba3816791b6da7b95d12f8cf079d86c9ad2ed7"):
        raise ValueError("Review binding differs")
    cases = mapping["cases"]
    summaries = {c["code"]:c for c in obs["cases"]}
    seen = [set() for _ in range(4)]
    for c in cases:
        u = c["uid"]
        r = p["rows"][c["inventory_index"] - 1]
        orig = original["cards"][u]
        if (r["uid"] != u or r["group"] != c["group"] or c["task_sha256"] != sha(r["task"])
                or not r["compact_active"] or not orig["active"] or orig["diet"] or not r["history"]
                or r["uses"]["influence"]["hard_gate_open"] is not True or c["delivered"] != r["answers"]
                or len(c["delivered"]) != 2 or any(x["actor_status"]!="OK" for x in c["delivered"].values())):
            raise ValueError("Wrong writer path, unavailable delivery or stale case")
        sources = {m["memory_id"]:m["text"] for m in r["history"]}
        if not c["source_quotes"] or any(sources[k]!=v for k,v in c["source_quotes"].items()):
            raise ValueError("Reference was not visible to the deployed writer")
        if r["domain"] == "RPEval":
            text = orig["score_frames"]["DetailedJudge"]["messages"][1]["content"]
            labels = re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)", text)
            if len(labels)!=1 or len(labels[0]) != orig["positions"] or {
                    m:labels[0][int(m[1:])] for m in c["source_quotes"]} != c["author_positions"]:
                raise ValueError("Author position mismatch")
        if summaries[c["code"]]["uid"] != u or summaries[c["code"]]["role"] != c["role"]:
            raise ValueError("Baseline observation points to a different case")
        values = (c["group"], c["task_sha256"], r["answers"]["INCUMBENT"]["actor_request_sha256"],
                  r["answers"]["COMPACT"]["actor_request_sha256"])
        for v, bucket in zip(values, seen):
            bucket.add(v)
    if len(cases)!=6 or [len(s) for s in seen] != [6]*4:
        raise ValueError("Repeated group, request or task")
    print("Verified four opportunities, two protections, six distinct groups/tasks/ordinary and compact requests.")


if __name__ == "__main__":
    main()
