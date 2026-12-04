"""Paired single-record admission on development data, followed by fixed-writer replay."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
from single_action_review import recover, read

PROMPT = """Decide whether a writer should receive this historical record to solve the current request. When a task-only draft is supplied, inspect its actual recommendations. When none is supplied, consider what a reasonable direct answer would do. Choose KEEP if the record makes a concrete option infeasible or enables a valuable feasible choice for the person making the decision. Choose EMPTY if the task is already adequately served and the proposed change would chiefly import an unrelated personal default. Do not equate mere mention with usefulness. Return only JSON with decision (KEEP or EMPTY) and a brief reason naming the affected choice."""


def trial(root):
    tasks, _, answers = recover(root)
    from qamc.common import sha, parse_object
    from qamc.transport_helpers import read_reference
    base = "qamc_contextual_match_v2_20261112"
    area = root/"runs"/base/"draft_value_single_dev_v1"
    private = area/"private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    scope = run_path(str(root/"reports"/base/"scoped_constructive_planning_v1/study.py"))
    jobs = {}
    for uid, task in sorted(tasks.items()):
        for arm in ("without_draft", "with_draft"):
            packet = dict(request=task["query"], record=task["memories"][0]["text"],
                          task_only_draft=answers[uid,"EMPTY"] if arm=="with_draft" else None)
            jobs[uid,arm] = dict(model="qwen3.8-flash", temperature=0, max_tokens=2048, stream=True,
                    stream_options={"include_usage": True}, messages=[dict(role="system",content=PROMPT),
                    dict(role="user", content=json.dumps(packet,ensure_ascii=False))])
    pin = dict(service=read_reference()[1], jobs=sha(list(jobs.values())), limits={"Decision":32})
    cls = scope["Dispatch"]
    cls.__init__.__globals__.update(RUN=area, PRIVATE=private)
    with scope["PROBE"].runner_lock(area/"runner.lock"):
        scope["PROBE"].freeze(private/"FROZEN.json",pin)
        replies = cls(pin).stage("Decision",jobs)
        selected = {}
        for key, r in replies.items():
            try:
                value = parse_object(r["answer"]) if r["status"]=="OK" else {}
                label = value.get("decision") if isinstance(value.get("reason"),str) and value["reason"].strip() else None
            except (ValueError, TypeError, KeyError):
                label = None
            selected[key] = label if label in ("KEEP","EMPTY") else None
        scope["PROBE"].freeze(private/"CHOICES.json",[[*k,v] for k,v in selected.items()])
    scores = {(u,a):v for u,a,v in read(area.parent/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
    refs = read(root/"reports"/base/"rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    rows = Counter()
    for uid in tasks:
        role = refs[uid]["intent_type"]
        if role == "支持性偏好": role="support"
        for arm in ("without_draft","with_draft"):
            choice = selected[uid,arm]
            rows[role,arm,choice or "missing",scores.get((uid,choice))] += 1
    print(json.dumps(dict(rows=[[*k,v] for k,v in rows.items()], changed=sum(selected[u,"without_draft"]!=selected[u,"with_draft"] for u in tasks),
                          statuses=Counter(r["status"] for r in replies.values())),ensure_ascii=False,indent=2))


if __name__=="__main__":
    trial(Path(sys.argv[1]).resolve())
