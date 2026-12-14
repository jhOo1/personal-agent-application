"""Generate new two-part proposals. No comparison score enters a writer request."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import assembly_design as design
from confirmation import compile_checked, LOCK as CHECKED
from confirmation_results import require
from paired_jobs import options, run_jobs, ask, wire, b, base, FINGERPRINT, validated, VERSION
from functools import partial

LOCK = b.fill.sha([CHECKED, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                               for f in (design.__file__, __file__)]])
SEED = "Propose one bundle using only the supplied catalog and request. No personal records are available."
ADD = ("Propose one additional bundle. If a previous proposal is supplied, return a different pair. "
       "Use any available guest requirements to find the lowest-cost compatible bundle. "
       "Ignore the organizer's own tastes when booking for another person. "
       "If guest information is absent, use the request and catalog alone.")


def generate(client, key, task, profiles, catalog):
    label = design.NAME + "/" + key
    plan = validated(client, f"{VERSION}/{label}/Plan", "Plan", wire(base.PLAN, task, 4096),
                     partial(base.plan, task))
    plain = base.project(task, plan, [], set())

    def propose(stage, prompt, payload):
        return ask(client, label + "/" + stage, "Write-exclusion",
                   wire(base.WRITE + "\n" + prompt, payload, 8192))

    # Only names from the catalog can be transmitted as a previous proposal.
    seed = design.parse(catalog, propose("first", SEED, plain))
    results = []
    for records in profiles:
        # Project the compiled evidence, then align the same task plan for the other conditions.
        try:
            packet = compile_checked(client, label, task, records)
            bad = False
        except ValueError as exc:
            if not isinstance(exc, json.JSONDecodeError) and not str(exc).startswith(
                    ("Invalid ", "No unique owner", "Unanchored ", "No intact ",
                     "Missing outer array", "Too many aspects")):
                raise
            packet, bad = plain, True
        require(packet["assignment"] == task, "Changed task")
        bare = dict(packet, decisions=[dict(d, evidence=[]) for d in packet["decisions"]])
        require(bare == plain, "Changed plan")
        views = dict(compiled=packet, raw=dict(bare, records=records), public=bare)
        outputs = {}
        for arm in sorted(views, key=lambda a: b.fill.sha([label, records, a])):
            text = propose("second", ADD, dict(views[arm], previous=seed))
            outputs[arm] = design.parse(catalog, text)
        visible = sorted({e["source"] for d in packet["decisions"] for e in d["evidence"]})
        results.append(dict(visible=visible, fallback=bad, outputs=outputs))
    return dict(seed=seed, profiles=results)


def main(args):
    cases = {key: (menu["task"], menu["profiles"], {k: menu[k] for k in ("left", "right")})
             for key, menu in design.menus()}
    jobs = {key: b.fill.sha([LOCK, case]) for key, case in cases.items()}
    require(len(jobs) == 16, "Cohort drift")
    print(LOCK, flush=True)
    run_jobs(args, design.NAME, jobs, lambda c, k: generate(c, k, *cases[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for label, digest in jobs.items():
            row = json.loads((args.out / design.NAME / (label + ".json")).read_bytes())
            require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT, "Stale run")
            rows[label] = row
        b.fill.save(args.save, dict(version=LOCK, rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    main(p.parse_args())
