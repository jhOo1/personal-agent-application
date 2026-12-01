"""Finish cells omitted by the uncommunicated sharing-row parser limit."""
import argparse
from pathlib import Path

from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference

import construct
import prompts
import study


PRIMARY = study.RUN
RUN = PRIMARY.with_name(PRIMARY.name + "_sharing_recovery")
PRIVATE = RUN / "private"
LIMITS = {"Upper": 3, "ConstructActor": 9, "DetailedJudge": 9, "Figure14Judge": 9}


def expanded_proposal(public, parsed):
    sharing = construct.checked_rows(parsed["sharing"], 6)
    first = construct.proposal(public, {**parsed, "sharing": sharing[:3]})
    if len(sharing) <= 3:
        return first
    extra = construct.proposal(public, {"evidence": [], "conditions": [], "sharing": sharing[3:]})
    first["sharing"].update({f"R{i}": item for i, item in enumerate(extra["sharing"].values(), 4)})
    union = {r["memory_id"] for v in (first, extra) for r in v["task"]["memories"]}
    first["task"]["memories"] = [r for r in public["memories"] if r["memory_id"] in union]
    return first


def prepare():
    frozen = study.CORE.READ(PRIMARY / "private/FROZEN.json")
    service = read_reference()[1]
    if frozen["service"] != service:
        raise ValueError("Original service is no longer available")
    catalog = study.CORE.response_catalog(PRIMARY, "Proposal", service)
    chosen, saved = {}, {}
    for uid, row in frozen["cards"].items():
        result = catalog[uid, "PROPOSE"]
        request = study.wire(row, prompts.PROPOSE, row["public"])
        if request != result["wire"]:
            raise ValueError("Original proposal request is not an exact match")
        answer = parse_object(result["answer"])
        if len(answer["sharing"]) <= 3:
            continue
        try:
            construct.proposal(row["public"], answer)
        except ValueError as exc:
            if str(exc) != "Invalid row count":
                raise
        else:
            raise ValueError("Expansion is intended only for the omitted cohort")
        expanded_proposal(row["public"], answer)
        if "native" not in row:
            raise ValueError("Expected an exact existing native endpoint")
        chosen[uid], saved[uid] = row, result
    if len(chosen) != 3:
        raise ValueError("Original parser omissions changed")
    files = ("recover_sharing.py", "SHARING_RECOVERY.md", "run_recovery.sh", *study.FROZEN_FILES)
    return {"cards": chosen, "service": service, "limits": LIMITS, "saved_proposals": saved,
            "code": {f: sha((study.HERE / f).read_bytes()) for f in files},
            "primary_freeze_sha256": sha(frozen)}


class Parser:
    """Use the preexisting guard functions for both parts of the same proposal."""

    proposal = staticmethod(expanded_proposal)
    proposed_upper = staticmethod(construct.proposed_upper)
    author_state = staticmethod(construct.author_state)
    structure = staticmethod(construct.structure)
    render = staticmethod(construct.render)


class Dispatch(study.Dispatch):
    def __init__(self, freeze):
        super().__init__(freeze)
        self.saved = freeze["saved_proposals"]

    def stage(self, tag, jobs, score=False):
        if tag != "Proposal":
            return super().stage(tag, jobs, score)
        for (uid, _), request in jobs.items():
            if self.saved[uid]["wire"] != request:
                raise ValueError("Proposal recovery request changed")
        self.stats[tag] = {"logical": len(jobs), "new_dispatch_slots": 0,
                           "archived_proposals": len(jobs)}
        return {key: {"status": "OK", "answer": self.saved[key[0]]["answer"]} for key in jobs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    args = parser.parse_args()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    marker = PRIVATE / "FROZEN.json"
    with study.PROBE.runner_lock(RUN / "runner.lock"):
        if args.action == "freeze":
            plan = prepare()
            study.PROBE.freeze(marker, plan)
            print({"cohort": len(plan["cards"]), "fingerprint": sha(plan)})
            return
        plan = study.CORE.READ(marker)
        if (plan["service"] != read_reference()[1] or any(
                sha((study.HERE / f).read_bytes()) != h for f, h in plan["code"].items())):
            raise ValueError("Recovery service or frozen code changed")
        if not (PRIMARY / "private/SETTLED.json").is_file():
            raise ValueError("Let the primary run settle before supplemental dispatch")
        study.RUN, study.PRIVATE = RUN, PRIVATE
        study.Dispatch, study.construct = Dispatch, Parser
        study.run(plan)


if __name__ == "__main__":
    main()
