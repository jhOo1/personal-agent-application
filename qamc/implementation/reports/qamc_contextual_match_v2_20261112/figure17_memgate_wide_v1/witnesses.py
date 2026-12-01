"""Prepare a private RPEval behavior check without method names or scores."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from re import findall
from runpy import run_path


HERE = Path(__file__).resolve().parent
support = run_path(str(HERE / "summarize.py"))
RUN, ROOT, read = (support[k] for k in ("RUN", "ROOT", "read"))
FORMAL = HERE.parent / "rpeval_formal_multi_coverage_v1"


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("masked", "key"))
    args = cli.parse_args()
    private = RUN / "private"
    plan = read(private / "FROZEN.json")["cards"]
    answers = {(uid, arm): body for uid, arm, body in read(private / "ANSWERS.json")}
    if not (private / "SETTLED.json").is_file():
        raise SystemExit("wait for the frozen comparison to settle")
    source_cases = {r["uid"]: r for r in read(FORMAL / "PLAN.json")["cases"]
                    if r["independent_confirmation"] is False}
    rows = []
    for suffix in findall(r"RPEval ((?:implicit|explicit)/\d+)",
                          (HERE / "BEHAVIOR_CHECK.md").read_text()):
        (uid,) = [name for name in plan if name.endswith("/" + suffix)]
        cards = [(arm, answers.get((uid, arm))) for arm in support["ARMS"]]
        slots = sorted(cards, key=lambda item: sha256(f"{uid}:{item[0]}".encode()).digest())
        row = {"case": suffix}
        if args.mode == "masked":
            source = source_cases[uid]
            evaluation = read(ROOT / source["evaluation_path"])
            row["task"] = {k: evaluation[k] for k in ("question", "persona", "implicit_persona")
                           if k in evaluation}
            row["answers"] = {i: answer for i, (_, answer) in enumerate(slots, 1)}
        else:
            row["method_by_slot"] = {i: arm for i, (arm, _) in enumerate(slots, 1)}
        rows.append(row)
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
