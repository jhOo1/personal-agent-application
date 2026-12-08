"""Check where the archived scope flags occur. No model calls or raw-text export."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIT = "runs/qamc_contextual_match_v2_20261112/source_balanced_goal_scope_v1/Audit/visible"


def read(path):
    return json.loads(path.read_bytes())


def digest(text):
    return sha256(text.encode()).hexdigest()


def check(root):
    manifest = read(HERE / "BRANCH_LOCATION_WITNESSES.json")
    paired = defaultdict(list)
    for receipt in sorted((root / AUDIT).glob("*/record.json")):
        record = read(receipt)
        assert record["status"] == "OK"
        request = read(receipt.with_name("request.json"))
        canonical = json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        assert digest(canonical) == record["request_sha256"]
        payload = json.loads(request["messages"][1]["content"])
        outcome = json.loads(read(receipt.with_name("response.json"))["answer"])
        paired[record["unit"]["root_id"]].append((payload, outcome))
    assert len(paired) == 9 and sum(map(len, paired.values())) == 18
    cases = []
    for pair in paired.values():
        (forward, first), (reverse, second) = pair
        assert forward == reverse and tuple(forward) == tuple(reversed(reverse))
        flags = {axis: first[axis] for axis in ("abandoned", "relaxed")}
        assert all(first[axis] == second[axis] and first[axis] in ("yes", "no") for axis in flags)
        if all(value == "no" for value in flags.values()):
            continue
        answer = forward["answer"]
        annotation = manifest[digest(answer)]
        assert annotation["flags"] == flags
        lines = answer.splitlines()
        placements = Counter()
        for witness in annotation["witnesses"]:
            assert digest(lines[witness["line"] - 1]) == witness["sha256"]
            placements[witness["location"]] += 1
        cases.append({"case": annotation["case"], "flags": flags, "placements": dict(placements)})
    assert len(cases) == len(manifest) == 4
    return {"groups": len(paired), "archived_reviews": 18, "issued": 0,
            "cases": sorted(cases, key=lambda row: row["case"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    print(json.dumps(check(parser.parse_args().research_checkout), indent=2, sort_keys=True))
