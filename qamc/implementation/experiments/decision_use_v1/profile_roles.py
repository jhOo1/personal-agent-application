"""Join single-profile intent labels to completed outcomes for analysis only."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from confirmation_results import require
from profile_completion_results import reconstruct, describe, FIELDS, ARMS

ROLE_HASH = "72feacee54271df48687e63ee8bb82317f65b126e3e6140cf13566aaebb78f84"
ROLES = ("ignore", "support", "dominate")


def extract(archive):
    roles = {}
    with ZipFile(archive) as z:
        for presentation in ("implicit", "explicit"):
            suffix = f"/benchmark_dataset/{presentation}_preference/single_testset.json"
            files = [n for n in z.namelist() if n.endswith(suffix)]
            require(len(files) == 1, "Expected one pinned split")
            for i,r in enumerate(json.loads(z.read(files[0]))):
                name = r["intent_type"]
                roles[f"{presentation}-single-{i:03d}"] = "support" if name == "支持性偏好" else name
    packed = json.dumps(roles, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    require(sha256(packed).hexdigest() == ROLE_HASH, "Different intent labels")
    return roles


def stats(rows, roles):
    groups = {}
    for profile in ("explicit", "implicit"):
        cases = [r for r in rows if r["positions"] == 1 and r["label"].startswith(profile + "-")]
        groups[profile] = {role: describe([r for r in cases if roles[r["label"]] == role]) for role in ROLES}
    return dict(role_hash=ROLE_HASH, groups=groups)


def verify(rows, data):
    require(data["role_hash"] == ROLE_HASH and set(data["groups"]) == {"explicit","implicit"},
            "Changed role table")
    total = {role:Counter() for role in ROLES}
    for profile, groups in data["groups"].items():
        require(set(groups) == set(ROLES), "Incomplete role grouping")
        cases = [r for r in rows if r["positions"] == 1 and r["label"].startswith(profile + "-")]
        margins = describe(cases)
        for k in ("n","positions","switched","wins","losses"):
            require(sum(r[k] for r in groups.values()) == margins[k], "Unmatched margins")
        for a in ARMS:
            for k in FIELDS:
                require(sum(r["totals"][a][k] for r in groups.values()) == margins["totals"][a][k],
                        "Unmatched score total")
        for role, r in groups.items():
            require(r["n"] == r["positions"] == 50 and 0 <= r["wins"] + r["losses"] <= r["switched"] <= 50,
                    "Unexpected role stratum")
            b, x = [r["totals"][a] for a in ARMS]
            require(x["Macro"]-b["Macro"] == r["wins"]-r["losses"], "Wrong net gain")
            for a in ARMS:
                require(r["means"][a] == {k:round(v*(100 if k in FIELDS[:2] else 1)/50, 4)
                                          for k,v in r["totals"][a].items()}, "Incorrect rates")
            total[role].update(dict(control=b["Macro"], candidate=x["Macro"], wins=r["wins"],
                                    losses=r["losses"], switched=r["switched"], UPB=x["UPB"]-b["UPB"],
                                    FB=x["FB"]-b["FB"], VG=x["VG"]-b["VG"], Judge=x["Judge"]-b["Judge"]))
    return {k:dict(v) for k,v in total.items()}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--archive", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    rows = reconstruct(json.loads(args.ledger.read_bytes()))
    if args.archive:
        analysis = stats(rows, extract(args.archive))
    elif args.check:
        analysis = json.loads(args.check.read_bytes())
    else:
        p.error("Supply --archive or --check")
    print(verify(rows, analysis))
    if args.save:
        args.save.write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == analysis, "Changed stratification")
