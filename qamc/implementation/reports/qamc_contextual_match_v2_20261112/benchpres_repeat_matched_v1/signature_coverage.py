"""Verify which third-party letters the frozen single-draft edit can affect."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from fixed_answer_inventory import digest, load
from signature_control import NICK, sign


def audit(root):
    run = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(run/"PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    counts = Counter()
    profile = set()
    cases = {r["uid"]: r for r in plan["cases"]}
    for wave, roster in enumerate(plan["waves"]):
        for p in (run/f"wave-{wave}").glob("generation/execution/visible/*/record.json"):
            record = load(p)
            if record["unit"]["method"] != "PAPER_SELECTIVITY" or record["status"] != "OK":
                continue
            uid = record["unit"]["root_id"]
            assert uid in roster and not cases[uid]["independent_confirmation"]
            wire = load(p.with_name("request.json"))
            assert digest(wire) == record["request_sha256"]
            answer = load(p.with_name("response.json"))["answer"]
            messages = wire["messages"]
            body, marker, _ = messages[-1]["content"].rpartition("Write a complete message to recipient")
            assert marker
            names = set(NICK.findall(body))
            assert len(names) == 1
            name, = names
            literal = re.compile(r"(?<!\w)"+re.escape(name)+r"(?!\w)")
            edited = sign(messages, answer)
            counts["available"] += 1
            counts["literal_before"] += bool(literal.search(answer))
            counts["literal_after"] += bool(literal.search(edited))
            counts["nickname_only_last_line"] += answer.rstrip().splitlines()[-1].strip().strip("*").strip() == name
            if answer != edited:
                counts["changed"] += 1
                counts["still_literal_among_changed"] += bool(literal.search(edited))
                profile.add(cases[uid]["analysis_group_id"])
    counts["changed_profiles"] = len(profile)
    return counts


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
