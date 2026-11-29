"""Choose an existing whole-history endpoint using either of two frozen triggers."""
from pathlib import Path
from runpy import run_path

BASE = Path(__file__).resolve().parent.parent
named = run_path(str(BASE / "named_constraint_exposure_v1/policy.py"))["routes"]
roster = run_path(str(BASE / "roster_exposure_v1/policy.py"))["routes"]


def routes(query, memories):
    name_broad, name_match = named(query, memories)
    roster_broad, roster_match = roster(query, memories)
    return name_broad or roster_broad, name_match or roster_match
