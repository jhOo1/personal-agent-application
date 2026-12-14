"""Offline verification of request identities across advice, history and letters."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import os

# Import the local letter runner before the historical policy modifies sys.path.
import letter_panel
import unified as u
import advice
import exception_run
import profile_completion_run
import priority_results
from paired_jobs import b, local_client, wire
from panel import partition
from routing_check import advice_cases
from support_results import load
from confirmation_results import require
from soft_recovery import retry_writer


def checked_advice(out, assets, cache):
    stages = dict(frontier=exception_run.prior, exception=exception_run, completion=profile_completion_run)
    order = load("priority")
    aligned, reads = priority_results.project(
        priority_results.complete.reconstruct(load("profile_completion")), order, "both")
    index = {r["label"]:r for r in aligned}
    modes, eligible, changed = Counter(), set(), set()
    for key,t,h,_ in advice_cases(assets/"rp.zip"):
        path = u.branch(t,h)
        modes[path] += 1
        row = index[key]
        if path == "compile":
            eligible.add(key)
            tag = "rp/" + key
            expected = u.checks.replay_input(cache, tag, t, h)
            require(u.request(cache, tag, t, h, u.Incumbent()) == wire(*expected,8192),
                    "General advice writer mismatch")
            continue
        module = stages[row["wave"]]
        c = module.Fresh(cache)
        state = u.Incumbent(**order[key]) if key in order else u.Incumbent()
        req = u.request(c, key, t, h, state)
        require(row["changed"] == (req is not None), "Specialist trigger mismatch")
        if req is None:
            continue
        changed.add(key)
        answers = json.loads((out/module.NAME/(key+".json")).read_bytes())["answers"]
        suffix = "/writer" if row["wave"] == "frontier" else "/write"
        response = retry_writer(c, key+suffix, "Write-exclusion", req)
        expected = (answers[1] if isinstance(answers, list) else
                    answers["support"] if row["wave"] == "frontier" else answers["one_record"])
        require(b.fill.sha(response) == expected, "Changed specialist writer output")
    require(eligible == set(advice.cases(assets)) and not eligible.intersection(reads),
            "Advice branches overlap")
    overlap = {index[k]["question"] for k in reads} & {index[k]["question"] for k in eligible}
    require(not overlap and len(changed)==34, "New question overlap or intervention count")
    return dict(routes=dict(modes), general=len(eligible), reads=len(reads),
                changed_specialist=len(changed), shared_questions=len(overlap))


def checked_history(root, assets, cache):
    cards = partition(root)[0]
    modes = Counter(u.branch(c["task"], c["sources"]) for c in cards.values())
    count = 0
    for key,t,h,_ in u.checks.authority.assignments(root, assets):
        if key.startswith("rp/"):
            continue
        request = u.request(cache,key,t,h,u.Incumbent())
        require(request == wire(*u.checks.replay_input(cache,key,t,h),8192),
                "Persistent advice packet mismatch")
        count += 1
    require(modes=={"compile":478,"keep":22} and count==1246, "Unexpected dispatch")
    return dict(routes=dict(modes), verified_presentations=count)


def checked_letters(root):
    full = u.letters.lp.benchmark(root)
    rows, roster = full.dataset(root)
    modes, changed, potentials = Counter(), 0, 0
    for i,(row,item) in enumerate(zip(rows, roster, strict=True)):
        _,t,h,_ = full.public(row["prompt"])
        modes[u.branch(t,h)] += 1
        cues = letter_panel.lp.author_cues(h)
        for draw in (1,2,3):
            key = f"{i:03d}-QAMC-{draw}"
            text,_ = letter_panel.original(root,key,item,draw)
            req = u.request(None,key,t,h,u.Incumbent(draft=text))
            if cues:
                brief = letter_panel.lp.editor_wire(t["query"],text,cues,"brief")
                require(req==letter_panel.joint.joint_request(full,row,brief), "Changed letter request")
                changed += 1
            else:
                require(req is None, "Unplanned brevity intervention")
            if u.letter_perspective.directions(h):
                require(req is None, "Overlapping author edits")
                potentials += 1
    require(modes=={"edit":390} and changed==potentials==234, "Letter routing mismatch")
    return dict(routes=dict(modes), presentations=len(rows)*3, brevity=changed,
                separate_perspective=potentials)


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    cache = local_client(args.out)
    values = {}
    for label, compute, params in [
        ("advice", checked_advice, (args.out, args.assets, cache)),
        ("history", checked_history, (args.root, args.assets, cache)),
        ("letters", checked_letters, (args.letters,)),
    ]:
        values[label] = compute(*params)
        print(label, values[label], flush=True)
    if args.save:
        args.save.write_text(json.dumps(values,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(values == json.loads(args.check.read_bytes()), "Routing report drift")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for param in ("root","out","assets","letters"):
        p.add_argument(param,type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    main(p.parse_args())
