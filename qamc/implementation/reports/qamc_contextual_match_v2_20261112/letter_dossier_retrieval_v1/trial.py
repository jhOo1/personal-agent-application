import json
from pathlib import Path
from runpy import run_path
import sys
from select_facts import select

HERE = Path(__file__).resolve().parent


def make_arms(full, user):
    arms = []
    for arm, facts in select(user["query"],user["fixed_facts"]).items():
        message = dict(full["messages"][1],content=json.dumps(dict(user,fixed_facts=facts),ensure_ascii=False))
        arms.append((arm,dict(full,messages=[full["messages"][0],message])))
    return arms


if __name__ == "__main__":
    previous = run_path(str(HERE.parent/"letter_dossier_exposure_v1/trial.py"))
    previous["run"](Path(sys.argv[1]).resolve(), HERE, make_arms)
