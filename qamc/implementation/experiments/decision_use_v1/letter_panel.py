"""Full-panel effect of the locked joint editor. Generate only the two missing rounds."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import letter_joint as joint
import letter_extend as extension
from confirmation_results import require
from paired_jobs import b, local_client, run_jobs, options, FINGERPRINT

lp = joint.lp
NAME = "letter-panel-v1"
PARENT = "bcd79618cfb442ba35b689150d882bced032a7c2facf197bbfc1e622feb659be"
LOCK = b.fill.sha([PARENT, sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])
FIELDS = ("joint", "complete", "AAR", "MR", "applicable", "inapplicable")


def encode(values):
    return [values[k] for k in FIELDS]


def original(root, label, entry, k):
    fname = label + ".json"
    paths = [f for f in (root / "receipts", *sorted(root.glob("selector-recovery-*")))
             if (f / "answers" / fname).is_file()]
    require(len(paths) == 1, "Expected one original receipt")
    old = json.loads((paths[0] / "answers" / fname).read_bytes())
    scores = json.loads((paths[0] / "scores" / fname).read_bytes())
    digest = b.fill.sha(old["answer"])
    for r in (old, scores):
        require(r["uid"] == entry["uid"] and r["index"] == entry["index"] and r["method"] == "QAMC"
                and r["draw"] == k and r["answer_sha256"] == digest, "Unmatched receipt")
    return old["answer"], scores


def panel(root, out, full):
    require(extension.LOCK == PARENT, "Editor drift")
    pilot = set(lp.panel(full, root))
    local = local_client(out)
    rows, roster = full.dataset(root)
    questions = sorted({r["question"] for r in roster})
    profiles = sorted({r["profile"] for r in roster})
    require(len(profiles) == 10 and len(questions) == 39, "Unexpected panel")
    index, cases, jobs = {}, {}, {}
    for i, (row, r) in enumerate(zip(rows, roster, strict=True)):
        _, task, sources, _ = full.public(row["prompt"])
        cues = lp.author_cues(sources)
        for k in (1, 2, 3):
            label = f"{i:03d}-QAMC-{k}"
            answer, scores = original(root, label, r, k)
            spec = None
            if cues:
                req = lp.editor_wire(task["query"], answer, cues, "brief")
                spec = joint.joint_request(full, row, req)
                require(spec != req and len(cues) == 1, "Companion preference changed")
            # Scoring fields only enter local verification and grading.
            ref = {a: row[a] for a in ("preference_attribute", "preference_label")}
            old = full.SCORER["letter_fields"](scores["fields"], ref)
            require(old == scores["scores"] and len(scores["fields"]) == 6, "Grading drift")
            entry = dict(i=i, task=questions.index(r["question"]), profile=profiles.index(r["profile"]),
                         draw=k, original=encode(old))
            index[label] = entry
            if spec is None:
                entry.update(origin="unchanged", final=entry["original"])
                continue
            if k > 1:
                entry["origin"] = "extension"
                cases[label] = row, spec
                jobs[label] = b.fill.sha([LOCK, label, row, spec, entry])
                continue
            # Replay the exact writer and all six judgments without a network client.
            initial = label in pilot
            slot = label if initial else f"{extension.NAME}/together_{label}"
            path = out / joint.NAME / (label + ".json") if initial else (
                out / extension.NAME / ("together_" + label + ".json"))
            previous = json.loads(path.read_bytes())
            draft = joint.editor(local, slot, spec)
            require(previous["answer"] == b.fill.sha(draft), "Stale round-one writer")
            fields, metrics = lp.judge(full, row, draft, local)
            require(len(fields) == 6 and previous["scores" if initial else "summary"] ==
                    joint.summary(draft, fields, metrics, row["preference_attribute"]), "Stale grade")
            entry.update(origin="pilot" if initial else "first", final=encode(metrics))
    require(len(index) == 1170 and sum(e["original"][0] for e in index.values()) == 631, "Parent drift")
    require(Counter(e["origin"] for e in index.values()) ==
            dict(unchanged=936, first=62, pilot=16, extension=156), "Incorrect intervention scope")
    return index, jobs, cases


def main(args):
    full = lp.benchmark(args.root.resolve())
    index, jobs, cases = panel(args.root.resolve(), args.out, full)
    print(LOCK, "matched", len(index), "new edits", len(jobs), flush=True)

    def execute(client, label):
        row, spec = cases[label]
        draft = joint.editor(client, NAME + "/" + label, spec)
        fields, metrics = lp.judge(full, row, draft, client)
        require(len(fields) == 6, "Missing attribute")
        return dict(answer=b.fill.sha(draft), scores=encode(metrics))

    run_jobs(args, NAME, jobs, execute)
    if args.replay or args.live:
        for label, digest in jobs.items():
            result = json.loads((args.out / NAME / (label + ".json")).read_bytes())
            require(result["input"] == digest and result["policy"] == FINGERPRINT, "Unpaired edit")
            index[label]["final"] = result["scores"]
        print("joint", sum(v["final"][0] for v in index.values()), "of", len(index))
        if args.save:
            ledger = dict(version=LOCK, fields=FIELDS, rows=list(index.values()))
            args.save.write_text(json.dumps(ledger, separators=(",", ":")).replace('},{"i":', '},\n{"i":')
                                 + "\n", encoding="utf-8")


if __name__ == "__main__":
    p = options(argparse.ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    main(p.parse_args())
