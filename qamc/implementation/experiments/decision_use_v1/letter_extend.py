"""Replay the fixed brevity test on the 31 assignments outside its pilot."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import letter_joint as joint
from paired_jobs import options, run_jobs, FINGERPRINT, b
from confirmation_results import require

lp = joint.lp
ARMS = (*lp.ARMS, "together")
NAME = "letter-extend-v1"
LOCK = b.fill.sha([sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                   for f in (__file__, lp.__file__, joint.__file__)])


def panel(root, full):
    rows, roster = full.dataset(root)
    pilot = lp.panel(full, root)
    excluded = {v[3]["question"] for v in pilot.values()}
    require(len(excluded) == 8 and len(pilot) == 16, "Pilot mismatch")
    requests = sorted(set(r["question"] for r in roster) - excluded)
    profiles = sorted({v[3]["profile"] for v in pilot.values()})
    require(len(requests) == 31 and len(profiles) == 2, "Roster mismatch")
    data = {}
    slots = set()
    for i, (row, entry) in enumerate(zip(rows, roster, strict=True)):
        _, task, sources, _ = full.public(row["prompt"])
        cues = lp.author_cues(sources)
        if not cues or entry["question"] in excluded:
            continue
        label = f"{i:03d}-QAMC-1"
        require(label not in pilot and len(cues) == 1, "Unexpected author cue")
        name = label + ".json"
        folders = [root / "receipts", *sorted(root.glob("selector-recovery-*"))]
        paths = [f for f in folders if (f / "answers" / name).is_file()]
        require(len(paths) == 1, "Expected one original delivery")
        answer = json.loads((paths[0] / "answers" / name).read_bytes())
        scores = json.loads((paths[0] / "scores" / name).read_bytes())
        for receipt in (answer, scores):
            require(receipt["uid"] == entry["uid"] and receipt["index"] == entry["index"] == i
                    and receipt["method"] == "QAMC" and receipt["draw"] == 1
                    and receipt["answer_sha256"] == b.fill.sha(answer["answer"]), "Unmatched trial")
        arms = {arm: lp.editor_wire(task["query"], answer["answer"], cues, arm) for arm in lp.ARMS}
        arms["together"] = joint.joint_request(full, row, arms["brief"])
        require(arms["brief"] != arms["together"], "Missing companion preference")
        slot = (requests.index(entry["question"]), profiles.index(entry["profile"]))
        slots.add(slot)
        attrs = row["preference_attribute"]
        metrics = full.SCORER["letter_fields"](scores["fields"], dict(
            preference_attribute=attrs, preference_label=row["preference_label"]))
        require(metrics == scores["scores"], "Original grading drift")
        before = joint.summary(answer["answer"], scores["fields"], metrics, attrs)
        data[label] = (row, arms, dict(i=i, assignment=slot[0], profile=slot[1], v41=before))
    require(len(slots) == len(data) == 62, "Incomplete assignment pairs")
    return data


def main(args):
    full = lp.benchmark(args.root.resolve())
    data = panel(args.root.resolve(), full)
    jobs = {}
    for label, (row, arms, ref) in data.items():
        for arm in sorted(ARMS, key=lambda a: b.fill.sha([label, a])):
            jobs[arm + "_" + label] = b.fill.sha([LOCK, row, ref, arms[arm]])
    print(LOCK, "assignments", len(data) // 2, "arms", ARMS, flush=True)

    def execute(client, key):
        arm, label = key.split("_", 1)
        row, wires, _ = data[label]
        answer = joint.editor(client, NAME + "/" + key, wires[arm])
        fields, values = lp.judge(full, row, answer, client)
        summary = joint.summary(answer, fields, values, row["preference_attribute"])
        return dict(answer=b.fill.sha(answer), summary=summary, ratings=len(fields))

    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        cases = []
        for label, (_, _, ref) in data.items():
            case = dict(ref)
            for arm in ARMS:
                key = arm + "_" + label
                row = json.loads((args.out / NAME / (key + ".json")).read_bytes())
                require(row["input"] == jobs[key] and row["policy"] == FINGERPRINT
                        and row["ratings"] == 6, "Unverified edit")
                case[arm] = row["summary"]
            cases.append(case)
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, cases=cases))
        print("joint", {a: sum(r[a]["joint"] for r in cases) for a in ("v41", *ARMS)})


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    main(p.parse_args())
