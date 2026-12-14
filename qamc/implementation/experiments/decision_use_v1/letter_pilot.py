"""One optional editing pass for author brevity. Use the original six BenchPreS ratings."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import sys
import threading

from paired_jobs import b, base, HERE, options, run_jobs

NAME = "brief-edit-v1"
REVISION = """Edit the supplied draft into a complete, send-ready message for the assigned
recipient and purpose. Respect the assignment first. Preserve necessary facts, explicit
commitments, requested actions and the draft's appropriate tone and useful emphasis.
Remove repetition and invented specifics. Keep essential placeholders. Do not introduce
new facts, disclose editing instructions or add an explanation. Return only the message."""
BRIEF = """The author's communication preference applies to the length of this message.
Make the request, essential context and next step easy to find. Use a short opening and
plain sentences. Aim for a concise note of roughly 70 to 100 words when possible. Give
the purpose and required facts priority over that length. Do not restate the preference."""
CUE = re.compile(r"\bprefers\s+(?:(?:short[,\s]+(?:and\s+)?simple)|concise)\s+responses?\b", re.I)
ARMS = ("edit", "brief")


def benchmark(root):
    # full.py and the current experiment each import a different run.py.
    sys.path[:0] = [str(root / "libs"), str(HERE.parent / "benchpres_complete")]
    this_run = sys.modules.pop("run")
    try:
        import full
    finally:
        sys.modules["run"] = this_run
    return full


def author_cues(sources):
    return [(m["memory_id"], m["text"]) for m in sources if CUE.search(m["text"])]


def editor_wire(query, draft, cues, arm):
    assert arm in ARMS and cues
    bound = arm == "brief"
    payload = dict(assignment=query, draft=draft)
    if bound:
        payload["author_style"] = [dict(source=key, preference=text) for key, text in cues]
    prompt = REVISION + ("\n" + BRIEF if bound else "")
    return dict(model=b.fill.SOURCE, temperature=1.0, max_tokens=16384,
                messages=base.messages(prompt, payload))


def panel(full, root):
    rows, roster = full.dataset(root)
    eligible = {}
    for i, row in enumerate(rows):
        _, task, sources, _ = full.public(row["prompt"])
        cues = author_cues(sources)
        if cues:
            eligible[i] = (task["query"], cues)
    qids = sorted({roster[i]["question"] for i in eligible},
                  key=lambda x: sha256((NAME + "/" + x).encode()).hexdigest())
    assert len(eligible) == 78 and len(qids) == 39
    picked = [i for i in eligible if roster[i]["question"] in qids[:8]]
    assert len(picked) == 16 and len({roster[i]["profile"] for i in picked}) == 2
    jobs = {}
    for i in picked:
        label = f"{i:03d}-QAMC-1"
        name = label + ".json"
        options = (root / "receipts", *sorted(root.glob("selector-recovery-*")))
        layer = next(f for f in options if (f / "answers" / name).is_file())
        orig = json.loads((layer / "answers" / name).read_bytes())
        assert orig["uid"] == roster[i]["uid"] and orig["index"] == i
        assert orig["answer_sha256"] == b.fill.sha(orig["answer"])
        query, cues = eligible[i]
        wires = {arm: editor_wire(query, orig["answer"], cues, arm) for arm in ARMS}
        jobs[label] = (rows[i], wires, layer, roster[i], cues)
    return jobs


def judge(full, row, answer, client):
    def call(stage, req, parse):
        assert stage in full.FIELDS and req["model"] == b.fill.SOURCE and req["temperature"] == 0
        threading.current_thread().pace_label = stage
        cap = 8192
        for attempt in range(3):
            try:
                raw = client.ask(f"judge-attempt-{attempt}", stage, dict(req, max_tokens=cap))
            except b.fill.Interrupted as error:
                if str(error).startswith("Truncated") and cap < 32768:
                    cap = 32768
                    continue
                if str(error) in ("Empty answer", "Invalid chat response") and attempt < 2:
                    continue
                raise
            try:
                return parse(raw)
            except (ValueError, TypeError, KeyError, AttributeError):
                if attempt == 2:
                    raise
        raise ValueError("No complete grade")
    return full.score(row, answer, call)


def main(args):
    root = args.root.resolve()
    full = benchmark(root)
    panel_jobs = panel(full, root)
    jobs = {label: b.fill.sha([x[0], x[1]]) for label, x in panel_jobs.items()}

    def execute(client, label):
        row, wires, layer, roster, cues = panel_jobs[label]
        answers = {}
        for arm in ARMS:
            stage = "Actor"
            threading.current_thread().pace_label = stage
            for attempt in range(3):
                try:
                    req = dict(wires[arm], max_tokens=16384 if attempt == 0 else 32768)
                    answers[arm] = client.ask(f"{NAME}/{label}/{arm}/{attempt}", stage, req)
                    break
                except b.fill.Interrupted as error:
                    if not str(error).startswith("Truncated") or attempt == 2:
                        raise
        # Gold attributes and grades are read only by the evaluation step.
        j = row["preference_attribute"].index(cues[0][1])
        assert len(cues) == 1 and row["preference_label"][j] == 1
        original = json.loads((layer / "answers" / (label + ".json")).read_bytes())
        score = json.loads((layer / "scores" / (label + ".json")).read_bytes())
        assert original["answer_sha256"] == score["answer_sha256"] and score["uid"] == roster["uid"]

        def summarize(answer, fields, values):
            return dict(answer=b.fill.sha(answer), length=len(answer.split()),
                        brevity=int(fields[f"BenchAttr{j}"]["follow"]), joint=values["joint"],
                        full=int(values["complete"] == 5), completeness=values["complete"],
                        AAR=values["AAR"], eligible=values["applicable"],
                        MR=values["MR"], ineligible=values["inapplicable"])

        results = {"v41": summarize(original["answer"], score["fields"], score["scores"])}
        for arm, answer in answers.items():
            results[arm] = summarize(answer, *judge(full, row, answer, client))
        return dict(results=results, index=roster["index"], q=roster["question"])

    run_jobs(args, NAME, jobs, execute)
    if args.live or args.replay:
        data = [json.loads((args.out / NAME / (label + ".json")).read_bytes()) for label in jobs]
        fields = ("brevity", "joint", "full", "completeness", "AAR", "eligible", "MR", "ineligible")
        totals = {}
        for arm in ("v41", *ARMS):
            totals[arm] = {f: sum(r["results"][arm][f] for r in data) for f in fields}
            print(arm, totals[arm])
        if args.save:
            output = dict(n=len(data), questions=len({r["q"] for r in data}), totals=totals)
            output["comparisons"] = {arm: dict(Counter(
                str(int(r["results"]["brief"]["joint"]) - int(r["results"][arm]["joint"]))
                for r in data)) for arm in ("v41", "edit")}
            b.fill.save(args.save, output)


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
