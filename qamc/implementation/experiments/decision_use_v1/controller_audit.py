"""Offline replay of the same assignment controller over three evaluation panels."""
from argparse import ArgumentParser
from collections import Counter
import json
import os
from pathlib import Path

import unified_audit as prior
import assignment_controller as control
import advice_access_run as advice
import editor_access_run as experiment
import router_audit as trial
import veto_run as delegated
from confirmation_results import require
from paired_jobs import b, FINGERPRINT, local_client, wire
from soft_recovery import retry_writer
from support_results import load


def checked_letters(root):
    full = prior.u.letters.lp.benchmark(root)
    rows, roster = full.dataset(root)
    edits = 0
    for i, (row, item) in enumerate(zip(rows, roster, strict=True)):
        _, task, h, _ = full.public(row["prompt"])
        cues = prior.letter_panel.lp.author_cues(h)
        for draw in (1, 2, 3):
            k = f"{i:03d}-QAMC-{draw}"
            draft, _ = prior.letter_panel.original(root, k, item, draw)
            spec = control.plan(None, k, task, h, control.Incumbent(draft=draft))
            require(spec.action == "edit" and spec.view is None, "Unexpected general review")
            if cues:
                raw = prior.letter_panel.lp.editor_wire(task["query"], draft, cues, "brief")
                expected = prior.letter_panel.joint.joint_request(full, row, raw)
                require(spec.writer == expected, "Incompatible author instructions")
                edits += 1
            else:
                require(spec.writer is None, "Unauthorized author edit")
    require(len(rows) == 390 and edits == 234, "Different letter roster")
    return dict(draws=len(rows)*3, changed=edits, kept=len(rows)*3-edits)


def delegated_requests(args, cache, cards):
    jobs, _ = delegated.old.prepare(args.root)
    changes = 0
    for k, case in jobs.items():
        task, h, _ = case
        client = delegated.Fresh(cache)
        reader = delegated.old.Reader(client, k)
        spec = control.plan(reader, k, task, h, control.Incumbent())
        texts, veto = delegated.deliveries(client, k, case)
        require(spec.action == "check_authority" and spec.view is None and
                (spec.writer is not None) == veto, "Delegation drift")
        if veto:
            actual = retry_writer(client, delegated.old.NAME + "/" + k + "/writer",
                                  "Write-exclusion", spec.writer)
            require(actual == texts["assigned"], "Delegated response drift")
            changes += 1
    kept = 0
    for i, row in cards.items():
        if control.core.action(row["task"], row["sources"]) == "keep":
            for j in prior.u.checks.authority.selected.prior.draws(row):
                spec = control.plan(None, f"{i:03d}-{j}", row["task"], row["sources"], control.Incumbent())
                require(spec == control.Plan("keep", None), "Unexpected intervention")
                kept += 1
    require(kept == 15, "Different fallback roster")
    return dict(commission_draws=len(jobs), revised=changes, other_kept=kept)


def check_editor(cache, k, step, case, args):
    arm, request, _ = experiment.inputs(cache, k, case, step.path)
    earlier = experiment.previous.inputs(cache, k, case, step.path)
    other = "bound" if step.path == "personal" else "focused"
    require(step.editor == request == earlier[arm] and step.specific == earlier[other],
            "Editorial requests differ")
    if args.screen:
        return
    row = json.loads((args.out / experiment.NAME / (k+".json")).read_bytes())
    require(row["policy"] == FINGERPRINT and row["answers"]["draft"] == b.fill.sha(case[2]),
            "Different initial draft")
    for name, req in [(arm, step.editor), (other, step.specific)]:
        text = retry_writer(cache, experiment.NAME+"/"+k+"/writer", "Write-exclusion", req)
        require(b.fill.sha(text) == row["answers"][name], "Different revised answer")


def checked_history(args, cache):
    cards = prior.partition(args.root)[0]
    modes = Counter(control.core.action(r["task"], r["sources"]) for r in cards.values())
    require(modes == dict(compile=478, check_authority=17, keep=5), "History routing changed")
    extra = delegated_requests(args, cache, cards)
    reviews, _, _ = trial.drafts(args)
    source = trial.archive.origins()
    authorized = load("router_audit")["assignments"]
    seen, paths, changed, invalid = set(), Counter(), Counter(), Counter()
    for key, task, h, ref in trial.general.authority.assignments(args.root, args.assets):
        if key.startswith("rp/"):
            continue
        k = key.split("/")[-1]
        require(k not in seen, "Duplicate draw")
        seen.add(k)
        spec = control.plan(cache, key, task, h, control.Incumbent())
        system, view = trial.general.replay_input(cache, key, task, h)
        require(spec.action == "compile" and spec.view == view and spec.writer == wire(system, view, 8192),
                "Different advice request")
        draft, grade = trial.archive.retrieve(cache, args.out, k, (system, view, h, None, ref), source[k])
        step = control.review(cache, k, spec, h, draft)
        paths[step.path] += 1
        if step.invalid:
            invalid[step.path] += 1
        require((step.path != "keep") == (k in reviews), "Review decision changed")
        require((step.editor is not None) == (k in authorized), "Edit permission changed")
        if k in reviews:
            path, case, old_score, _ = reviews[k]
            require(step.path == path and draft == case[2] and grade == old_score, "Review input drift")
            if k in authorized:
                require(authorized[k] == path and not step.invalid, "Wrong authorized path")
                check_editor(cache, k, step, case, args)
                changed[path] += 1
    require(paths == dict(personal=180, check=283, keep=783) and changed == dict(personal=27, check=133),
            "Incomplete review")
    return dict(tasks=dict(modes), draws=len(seen)+extra["commission_draws"]+extra["other_kept"],
                general=len(seen), inspections=dict(paths), changed=dict(changed), invalid=dict(invalid), **extra)


def checked_advice(args, cache):
    trials, hashes = advice.prepare(args)
    approved, invalid = 0, 0
    if not args.screen:
        for k, case in trials.items():
            recovered = advice.evaluate(cache, k, case, args.assets)
            r = json.loads((args.out / advice.NAME / (k+".json")).read_bytes())
            require(r.pop("policy") == FINGERPRINT and r.pop("input") == hashes[k] and recovered == r,
                    "Advice receipt drift")
            approved += int(r["authorized"])
            invalid += int(r["invalid"])
    return dict(draws=600, triggered=86, general=52, specialist=34, belief_screen=len(trials),
                revisions=None if args.screen else approved, invalid=None if args.screen else invalid)


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    b.fill.bridges(args.root.resolve())
    cache = local_client(args.out)
    require(cache.api is None, "Offline replay only")
    results = dict(history=checked_history(args, cache), letters=checked_letters(args.letters),
                   advice=checked_advice(args, cache))
    require(sum(r["draws"] for r in results.values()) == 3070, "Panel incomplete")
    print(json.dumps(results, indent=2))
    if args.save:
        require(not args.screen, "Only a complete offline replay can be saved")
        b.fill.save(args.save, results)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("root", "out", "assets", "letters"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--screen", action="store_true")
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
