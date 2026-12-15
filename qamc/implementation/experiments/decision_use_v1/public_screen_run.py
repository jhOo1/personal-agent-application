"""Review independently of any belief link, keeping the same number of review and edit slots."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from time import sleep

import public_screen as rule
import review_budget_run as parent
import review_budget_results as previous
from confirmation_results import require
from paired_jobs import FINGERPRINT, ask, b, local_client, options, run_jobs, wire
from support_results import load

NAME = "public-screen-1"
audit = parent.trial
general = audit.general
LOCK = b.fill.sha([parent.LOCK, sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                   sha256(Path(rule.__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root/"token-cache")
    require(parent.LOCK == previous.LOCK and b.fill.ACTIVE == "qwen3.8-flash-next", "Changed system")
    _, _, roster = general.prepare(args)
    # The personal-fact route always has priority and is unchanged in both systems.
    excluded = load("bound_check")["rows"]
    recovered = {k:v for k,v in roster.items() if k not in excluded}
    require(len(recovered) == 962, "Different public pool")
    tasks = {}
    for k, (_, _, view, _) in recovered.items():
        query = view["assignment"]
        req = wire(rule.PROMPT, dict(assignment=query), 4096)
        require(tasks.setdefault(k.split("-")[0], req) == req and
                json.loads(req["messages"][1]["content"]) == {"assignment":query}, "Wrong query")
    rule.select(recovered, dict.fromkeys(tasks))
    jobs = {k:b.fill.sha([LOCK, k, tasks[k]]) for k in sorted(tasks, key=rule.tie)}
    print(LOCK, b.fill.sha(jobs), len(recovered), len(jobs), flush=True)
    return recovered, tasks, jobs


def do(args, phase, jobs, evaluate):
    run_jobs(args, phase, jobs, evaluate)
    if not (args.live or args.replay):
        return {}
    result = {}
    for k, digest in jobs.items():
        row = json.loads((args.out / phase / (k+".json")).read_bytes())
        require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT, "Receipt drift")
        result[k] = row
    return result


def drafts(args, selected, roster):
    cache = local_client(args.out)
    origins = audit.archive.origins()
    history = {}
    for key, _, h, _ in general.authority.assignments(args.root, args.assets):
        if not key.startswith("rp/") and key.split("/")[-1] in selected:
            history[key.split("/")[-1]] = h
    prior = load("review_budget")
    _, _, before, _ = previous.validate(prior)
    data, reuse = {}, {}
    for k in sorted(selected):
        token, sys, view, ref = roster[k]
        h = history[k]
        assignment = view["assignment"]
        require(token == b.fill.sha([assignment, h])[:24], "Mismatched profile")
        draft, rating = audit.archive.retrieve(cache, args.out, k, (sys, view, h, None, ref), origins[k])
        i,j = map(int, k.split("-"))
        require(before[i][j] == rating, "Wrong draft")
        body = dict(assignment=assignment, draft=draft, focus=assignment["query"],
                    check=audit.claim.basis.GENERAL)
        read = wire(audit.claim.REVIEW, body, 4096)
        edit = wire(audit.claim.EDIT, body, 8192)
        if k in prior["rows"]:
            # Rebuild both neutral prompts and check the journal receipt for this draw.
            raw = ask(cache, parent.NAME+"/"+k+"/review", "Review", read)
            try:
                flag = audit.claim.locate(draft,raw)
            except (TypeError,ValueError):
                flag = None
            row = prior["rows"][k]
            require(flag is row["task"], "Different approval")
            phase = parent.old.NAME if row["reuse"] else parent.NAME
            text = parent.retry_writer(cache, phase+"/"+k+"/writer", "Write-exclusion", edit)
            stored = json.loads((args.out / parent.NAME / (k+".json")).read_bytes())
            require(stored["answer"] == b.fill.sha(text) and stored["score"] == row["score"],
                    "Different generic edit")
            reuse[k] = {field:row[field] for field in ("score", "changed", "task")}
        else:
            data[k] = (read, edit, draft, rating, ref, None)
    jobs = {k:b.fill.sha([LOCK, k, data[k]]) for k in sorted(data, key=rule.tie)}
    print("Generic revisions", len(jobs), "reuse", len(reuse), b.fill.sha(jobs), flush=True)
    return data, reuse, jobs


def main(args):
    roster, tasks, jobs = prepare(args)
    raw = do(args, NAME, jobs, lambda c,k: dict(priority=rule.parse(
             ask(c, NAME+"/"+k, "Review", tasks[k]))))
    if not raw:
        return
    priorities = {k:v["priority"] for k,v in raw.items()}
    selected = rule.select(roster, priorities)
    data, rows, fresh = drafts(args, selected, roster)
    if args.live:
        # The shared API initializes a new pacing window for each stage.
        sleep(61)
    if (args.out / "PAUSE").exists() and args.live:
        raise SystemExit(2)
    answers = do(args, NAME+"-edits", fresh, lambda c,k: parent.evaluate(c,k,data[k]))
    for k,item in answers.items():
        rows[k] = {field:item[field] for field in ("score", "changed", "task")}
    require(set(rows) == selected, "Incomplete budget")
    if args.save:
        b.fill.save(args.save, dict(version=LOCK, inputs=b.fill.sha(jobs), edits=b.fill.sha(fresh),
                                    priorities=priorities, rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
