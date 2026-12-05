"""Enumerate achievable paired action passes from published development counts."""
import json
from collections import Counter
from pathlib import Path


def summarize(data):
    assert data["order"] == ["QAMC_drive", "QAMC_ignore", "RP_drive", "RP_ignore"]
    counts = Counter()
    for row, frequency in data["outcomes"].items():
        fields = row.split("/")
        assert len(fields) == 4 and set(fields) <= {"pass", "fail"}
        qd, qi, rd, ri = [item == "pass" for item in fields]
        routes = {
            "both_qamc": qd and qi,
            "both_rp": rd and ri,
            "rp_drive_qamc_ignore": rd and qi,
            "qamc_drive_rp_ignore": qd and ri,
            "oracle_one_writer_per_family": (qd and qi) or (rd and ri),
            "oracle_one_writer_per_input": (qd or rd) and (qi or ri),
            "neither_writer_passes_driving": not (qd or rd),
            "neither_writer_passes_ignore": not (qi or ri),
            "unrecoverable_on_both_sides": not any([qd, qi, rd, ri]),
        }
        for key, passed in routes.items():
            counts[key] += frequency * int(passed)
    assert sum(data["outcomes"].values()) == data["families"]
    return dict(families=data["families"], **counts)


if __name__ == "__main__":
    source = Path(__file__).with_name("ASTRA_PAIRED_DEPLOYMENTS.json")
    print(json.dumps(summarize(json.loads(source.read_text())), indent=2))
