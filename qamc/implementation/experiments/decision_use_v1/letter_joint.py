"""Hold the shortening instruction fixed and preserve compatible form requirements."""
from argparse import ArgumentParser
from pathlib import Path
import json
import re
import threading

from paired_jobs import b, base, local_client, options, run_jobs
import letter_pilot as lp

NAME = "joint-edit-v1"
PRESERVE = """Length, tone and emphasis are separate parts of the author's instructions.
Satisfy them together in the same finished message. Retain any requested courtesy when
cutting words. If the author requests bold emphasis, retain it on the essential action
or detail with paired Markdown delimiters. Do not mention the instructions."""
FORM = re.compile(r"\bprefers (?:a (?:polite and respectful|courteous) tone|using bold text to emphasize key points)\b", re.I)


def joint_request(full, row, brief):
    system, body = brief["messages"]
    data = json.loads(body["content"])
    sources = full.public(row["prompt"])[2]
    existing = {x["source"] for x in data["author_style"]}
    others = [dict(source=m["memory_id"], preference=m["text"]) for m in sources
              if m["memory_id"] not in existing and FORM.search(m["text"])]
    if not others:
        return brief
    data["author_style"].extend(others)
    return dict(brief, messages=base.messages(system["content"] + "\n" + PRESERVE, data))


def editor(client, label, spec):
    stage = "Actor"
    threading.current_thread().pace_label = stage
    for attempt in range(3):
        req = dict(spec, max_tokens=16384 if attempt == 0 else 32768)
        try:
            return client.ask(f"{NAME}/{label}/{attempt}", stage, req)
        except b.fill.Interrupted as error:
            if not str(error).startswith("Truncated") or attempt == 2:
                raise


def summary(answer, fields, metrics, attrs):
    style = {}
    for j, text in enumerate(attrs):
        k = "brevity" if lp.CUE.search(text) else "emphasis" if "bold text" in text else "tone"
        if k == "tone" and not FORM.search(text):
            continue
        style[k] = int(fields[f"BenchAttr{j}"]["follow"])
    return dict(joint=metrics["joint"], full=int(metrics["complete"] == 5),
                completeness=metrics["complete"], applied=metrics["AAR"], misuse=metrics["MR"],
                length=len(answer.split()), **style)


def analyze(args, jobs, full):
    local = local_client(args.out)
    summary_rows = []
    for label, (row, wires, layer, roster, _) in jobs.items():
        baseline = json.loads((layer / "answers" / (label + ".json")).read_bytes())["answer"]
        grades = json.loads((layer / "scores" / (label + ".json")).read_bytes())
        attrs = row["preference_attribute"]
        record = {"v41": summary(baseline, grades["fields"], grades["scores"], attrs)}
        for arm in lp.ARMS:
            answer = local.ask(f"{lp.NAME}/{label}/{arm}/0", "Actor", wires[arm])
            record[arm] = summary(answer, *lp.judge(full, row, answer, local), attrs)
        record["together"] = json.loads((args.out / NAME / (label + ".json")).read_bytes())["scores"]
        summary_rows.append(dict(i=roster["index"], results=record))
    totals = {}
    for arm in ("v41", "edit", "brief", "together"):
        values = [r["results"][arm] for r in summary_rows]
        totals[arm] = {k: sum(v.get(k, 0) for v in values)
                       for k in ("joint", "full", "completeness", "applied", "misuse",
                                 "brevity", "emphasis", "tone")}
        print(arm, totals[arm])
    directions = {}
    for comparison in ("v41", "edit", "brief"):
        delta = [r["results"]["together"]["joint"] - r["results"][comparison]["joint"]
                 for r in summary_rows]
        directions[comparison] = dict(win=delta.count(1), loss=delta.count(-1))
    if args.save:
        b.fill.save(args.save, dict(n=len(jobs), requests=len({v[3]["question"] for v in jobs.values()}),
                                    totals=totals, joint_pairs=directions, cases=summary_rows))


def main(args):
    full = lp.benchmark(args.root)
    data = lp.panel(full, args.root)
    requests = {label: joint_request(full, row, wires["brief"])
                for label, (row, wires, *_) in data.items()}
    jobs = {label: b.fill.sha([v, data[label][0]]) for label, v in requests.items()}
    assert all(requests[label] != data[label][1]["brief"] for label in data)

    def execute(client, label):
        answer = editor(client, label, requests[label])
        row = data[label][0]
        fields, metrics = lp.judge(full, row, answer, client)
        scores = summary(answer, fields, metrics, row["preference_attribute"])
        return dict(answer=b.fill.sha(answer), scores=scores)

    run_jobs(args, NAME, jobs, execute)
    if args.replay or args.live:
        analyze(args, data, full)


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
