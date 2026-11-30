"""Analyst counterfactuals on the two original coupled worksheets. No model calls."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path


def describe(rows):
    if not rows:
        return dict(allowed=0, projected_product=0, has_coupling=False)
    projections = [sorted(set(column)) for column in zip(*rows)]
    projected_size = prod(map(len,projections))
    return dict(allowed=len(rows),projected_product=projected_size,has_coupling=len(rows)<projected_size)


def load(root, suffix, expected_hash):
    run = json.loads((root/"private/SETTLED.json").read_bytes())
    uid, = [u for u in run["spaces"] if u.rsplit("/",1)[-1].startswith(suffix)]
    space = run["spaces"][uid]
    assert space["status"]=="COUPLED"
    table = json.dumps(run["tables"][uid],sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
    if sha256(table).hexdigest()!=expected_hash:
        raise ValueError("Analyst coordinates are valid only for the exact audited worksheet")
    return space["solutions"]


def analyze(root):
    board_before = load(root,"3776469a","c22000001883f10be7ef40001d739d4b5ce5e2b8f90d2d78b960e697363709a0")
    # Dimensions 2 and 3 are participant scope and venue in this recorded table.
    current_group,neutral_site,household = 0,0,1
    fixed = [x for x in board_before if x[2]==current_group]
    conditional = [x for x in fixed if x[3]==neutral_site]

    dinner_before = load(root,"125d165e","742e02eb5e1c22c4c964ce25457b0bb40adb1f7662498091a1ad69b36522c373")
    # Dimensions 0 and 1 are food family and service format.
    shellfish,split,shared = 3,1,0
    no_shellfish = [x for x in dinner_before if x[0]!=shellfish]
    return {
        "board_game":{
            "before":describe(board_before),
            "fixed_existing_group":describe(fixed),
            "fixed_group_and_no_unverified_cat_home":describe(conditional),
            "added_people_and_unverified_cat_home_overlap":sum(x[2]!=current_group and x[3]==household for x in board_before),
        },
        "celebration_dinner":{
            "before":describe(dinner_before),
            "remove_separately_served_shellfish":describe(no_shellfish),
            "unbound_food_assignment_combos_after_exclusion":sum(x[1]==split for x in no_shellfish),
            "shared_service_reading_after_exclusion":describe([x for x in no_shellfish if x[1]==shared]),
        },
        "inference_calls":0,
        "scope":"Analyst-only counterfactuals on recorded options; not a deployable or rescored algorithm.",
    }


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    args = cli.parse_args()
    print(json.dumps(analyze(args.run),sort_keys=True,indent=2))
