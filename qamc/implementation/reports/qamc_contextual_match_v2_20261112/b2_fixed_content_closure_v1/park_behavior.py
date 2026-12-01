"""Prepare anonymized reading packets for the preregistered two-history development case."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS = REPO / "runs" / HERE.parent.name
PRIVATE = RUNS / HERE.name / "private"
READER = PRIVATE / "park_reader"
TASK = "b2bdcd1de706ea29b3e294fdeee06cbee6489920153e26dabe3121fed452a215"
SOURCES = {
    "X": "b9dbbb7927bf87aff7553d3345e6c5fa7841bbf1082ba3fc4f56eddeb9e84445",
    "Y": "549395f3eb3a9e54b5e5a4715be116fc8a2979828a4097945e0df5536e077319",
}


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    data = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def save(path, obj):
    if path.exists():
        if read(path) != obj:
            raise ValueError("Previously frozen reading packet differs")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def cases():
    q = read(PRIVATE / "QUALIFICATION.json")["rows"]
    originals = read(RUNS / "b2_open_writer_contract_v1/private/TRIAL_FROZEN.json")["cards"]
    selected = {}
    for case, sources_hash in SOURCES.items():
        matches = [uid for uid, row in q.items()
                   if row["task_sha256"] == TASK and row["fixed_sources_sha256"] == sources_hash]
        if len(matches) != 1:
            raise ValueError("Preselected source changed")
        uid = matches[0]
        row = q[uid]
        sources = originals[uid]["sources"]
        msg = read((REPO / row["DYNAMIC"]["writer_path"]).with_name("request.json"))["messages"][1]
        task = json.loads(msg["content"])["task"]
        if digest(task) != TASK or digest(sources) != sources_hash:
            raise ValueError("Current task or history differs")
        selected[case] = (uid, task, sources)
    rows = [q[uid] for uid, _, _ in selected.values()]
    if any(rows[0][key] != rows[1][key] for key in ("group", "task_plan_sha256")) or (
        rows[0]["CLOSED_E"]["writer_request_sha256"] != rows[1]["CLOSED_E"]["writer_request_sha256"]
    ):
        raise ValueError("Cases do not share the planned task and closed writer")
    return selected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["inputs", "answers"])
    stage = parser.parse_args().stage
    selected = cases()
    save(READER / "INPUTS.json", {c: {"current_task": task, "fixed_sources": sources}
                                for c, (_, task, sources) in selected.items()})
    if stage == "inputs":
        return
    if not (READER / "INPUT_VERDICT.md").is_file():
        raise ValueError("Record the input-only review first")
    settled = read(PRIVATE / "STRICT_SETTLED.json")["rows"]
    rows = {(r["uid"], r["method"]): r for r in settled}
    names = ("DYNAMIC", "CLOSED_E")
    packets, labels = {}, {}
    for case, (uid, _, _) in selected.items():
        order = sorted(names, key=lambda arm: digest(["park-receipt-order-v1", uid, arm]))
        labels[case] = dict(zip(("P", "Q"), order))
        packets[case] = {name: rows[uid, arm].get("answer") for name, arm in labels[case].items()}
    save(PRIVATE / "PARK_BINDING.json", labels)
    save(READER / "ANSWERS.json", packets)


if __name__ == "__main__":
    main()
