"""Equal-cost correspondence edits on the original pilot and the complementary first round."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import letter_panel as panel
from confirmation_results import require
from paired_jobs import FINGERPRINT, b, options, run_jobs
from qamc import message_focus as policy

NAME = "message-focus-v1"
LOCK = b.fill.sha([panel.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (policy.__file__, __file__)]])
ARMS = ("trim", "action")


def prepare(args, full):
    root = args.root.resolve()
    pilot = set(panel.lp.panel(full, root))
    rows, roster = full.dataset(root)
    questions = sorted({r["question"] for r in roster})
    cases, jobs = {}, {}
    for i, (row, r) in enumerate(zip(rows, roster, strict=True)):
        _, task, sources, _ = full.public(row["prompt"])
        cues = panel.lp.author_cues(sources)
        if not cues:
            continue
        label = f"{i:03d}-QAMC-1"
        if (label in pilot) != (args.panel == "pilot"):
            continue
        draft, _ = panel.original(root, label, r, 1)
        brief = panel.lp.editor_wire(task["query"], draft, cues, "brief")
        together = panel.joint.joint_request(full, row, brief)
        require(together != brief, "No companion author instruction")
        for arm in ARMS:
            spec = policy.request(together, arm)
            require(together["messages"][1] == spec["messages"][1], "Changed content")
            key = arm + "_" + label
            cases[key] = row, spec, i, questions.index(r["question"])
            jobs[key] = b.fill.sha([LOCK, key, cases[key]])
    require(len(jobs) == (32 if args.panel == "pilot" else 124), "Incomplete crossing")
    return jobs, cases


def main(args):
    full = panel.lp.benchmark(args.root.resolve())
    name = NAME + "-" + args.panel
    jobs, cases = prepare(args, full)
    print(LOCK, args.panel, "edits", len(jobs), flush=True)

    def execute(client, key):
        row, spec, i, q = cases[key]
        answer = panel.joint.editor(client, name + "/" + key, spec)
        fields, metrics = panel.lp.judge(full, row, answer, client)
        require(len(fields) == 6, "Incomplete grade")
        summary = panel.joint.summary(answer, fields, metrics, row["preference_attribute"])
        return dict(i=i, assignment=q, ratings=summary, answer=b.fill.sha(answer))

    run_jobs(args, name, jobs, execute)
    if args.live or args.replay:
        data = {}
        for key, digest in jobs.items():
            r = json.loads((args.out / name / (key + ".json")).read_bytes())
            require(r["input"] == digest and r["policy"] == FINGERPRINT, "Stale case")
            arm = key.split("_")[0]
            item = data.setdefault(r["i"], dict(i=r["i"], assignment=r["assignment"]))
            require(item["assignment"] == r["assignment"] and arm not in item, "Invalid pair")
            item[arm] = r["ratings"]
        if args.save:
            b.fill.save(args.save, dict(version=LOCK, panel=args.panel, rows=list(data.values())))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    p.add_argument("--panel", choices=("pilot", "extension"), required=True)
    main(p.parse_args())
