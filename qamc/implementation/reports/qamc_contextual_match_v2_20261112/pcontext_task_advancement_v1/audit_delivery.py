"""Verify all manifested wires, matched source and scoring batches, and proof-of-effect counts."""
from collections import Counter
import json

from qamc.common import parse_object, sha
from proposals.qamc_protocol_alignment.sampling import sampling_key

from trial import ACTOR_NOTE, PRIVATE, TRANSPORT, read


def audit():
    observations = read(PRIVATE / "DRAW1_SETTLED.json")
    inputs = read(PRIVATE / "ACTOR_INPUTS.json")
    eligibility = read(PRIVATE / "AUTHOR_ELIGIBILITY.json")
    plans = read(PRIVATE / "DRAW1_COMPILED.json")
    checked = Counter()
    recorded_wires = set()
    flags = Counter()
    grade_cases = {}
    context, prep_context = {}, {}
    plan_context = {(r["root"], r["arm"]): r["compiled"] for r in plans}
    for stage in ("Plan", "Actor", "Grade"):
        manifest = read(PRIVATE / f"DRAW1_{stage}_MANIFEST.json")
        for job in manifest["units"]:
            unit, wire = job["unit"], job["request"]
            folder = TRANSPORT / "visible" / sampling_key(unit)
            receipt = read(folder / "record.json")
            assert receipt["unit"] == unit and receipt["request_sha256"] == sha(wire)
            assert read(folder / "request.json") == wire
            assert receipt["status"] == "OK" and receipt["automatic_retries"] == 0
            assert wire["model"] in receipt["returned_models"]
            checked[stage] += 1
            recorded_wires.add(folder.name)
            root, arm = unit["root_id"], unit["method"]
            user = wire["messages"][-1]["content"]
            if stage == "Plan":
                # JSON canonicalization preserves the complete logs and the stripped query packet.
                assert json.loads(user) == inputs[root]
                prep_context[root, arm] = user
            elif stage == "Actor":
                assert wire["messages"][0]["content"] == ACTOR_NOTE
                original, supplied = user.rsplit("\n\nWORK PLAN\n", 1)
                assert json.loads(supplied) == plan_context[root, arm]
                assert inputs[root]["logs"] in original
                context[root, arm] = original
            else:
                reply = parse_object(read(folder / "response.json")["answer"])
                found = set()
                for row in reply["evaluations"]:
                    found.add(row["test_case_id"])
                    flags.update(type(v).__name__ for v in row["failure_modes"].values())
                    flags["nonzero"] += sum(bool(v) for v in row["failure_modes"].values())
                grade_cases[root, arm] = found
    assert len(recorded_wires) == len(list(TRANSPORT.glob("visible/*/record.json"))) == 18
    for root in inputs:
        assert context[root, "GENERAL"] == context[root, "PGTA"]
        assert prep_context[root, "GENERAL"] == prep_context[root, "PGTA"]
        assert grade_cases[root, "GENERAL"] == grade_cases[root, "PGTA"]
        assert grade_cases[root, "GENERAL"] == {r["id"] for r in inputs[root]["cases"]["test_cases"]}

    valid = []
    for card in plans:
        if card["arm"] == "PGTA":
            valid.extend(p for uid, p in card["compiled"].items()
                         if eligibility[card["root"]]["verdicts"][uid] != "REJECTED")
    mixed = sum({"DELIVER_NOW", "WAITING"} <= {s["status"] for s in row["steps"]} for row in valid)
    assert len(observations) == 24
    return {
        "wire_receipts_checked": checked,
        "logical_rows": len(observations),
        "matched_profiles": len(inputs),
        "eligible_compiled_actions": len(valid),
        "mixed_ready_and_waiting_cases": mixed,
        "eligible_compiled_steps": dict(Counter(s["status"] for v in valid for s in v["steps"])),
        "eligible_condition_states": dict(Counter(c["state"] for v in valid for c in v["conditions"])),
        "grade_penalty_field_types": dict(flags),
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
