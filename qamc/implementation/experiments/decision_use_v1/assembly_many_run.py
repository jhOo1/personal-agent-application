"""Replicate the paired proposal experiment with more than two possible shared solutions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import assembly_run as base
import assembly_many as design
from paired_jobs import options, b, run_jobs, FINGERPRINT
from confirmation_results import require

LOCK = b.fill.sha([base.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                               for f in (design.__file__, __file__)]])


def main(args):
    cases = {key: (menu["task"], menu["profiles"], {k:menu[k] for k in ("left","right")})
             for key, menu in design.menus()}
    jobs = {k:b.fill.sha([LOCK, c]) for k,c in cases.items()}
    require(len(jobs) == 8 and all(len(v[1]) == 6 for v in cases.values()), "Cohort drift")
    print(LOCK, flush=True)
    run_jobs(args, design.NAME, jobs, lambda c,k:base.generate(c, k, *cases[k]))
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
