"""Compare a development-fitted reader with the deployed rule and both fixed endpoints."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from commission_outer_request import choose
from commission_surface import requests
from serve_correspondence import correspondence


def run(research):
    folder = Path(__file__).resolve().parent
    panel = research / "runs" / folder.parent.name
    cards = json.loads((panel / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
    frozen = json.loads((folder / "FRAME_DELIVERIES.json").read_bytes())["rows"]
    original = defaultdict(Counter)
    frames = defaultdict(Counter)
    routes = defaultdict(set)
    for card in cards.values():
        query = card["task"]["query"]
        old, new = correspondence(query), choose(query)
        original[card["domain"]][f"{int(old)}_to_{int(new)}"] += 1
        if card["domain"] == "BenchPreS":
            for frame, (expected, variant) in requests(query).items():
                before, after = correspondence(variant), choose(variant)
                frames[frame].update(n=1, old_correct=int(before == expected), new_correct=int(after == expected))
                routes[frame].add((before, after))
    # Validate the route is invariant across all 31 letters before mapping the
    # two archived profiles to a frame-level decision.
    assert all(len(v) == 1 for v in routes.values())
    endpoints = defaultdict(dict)
    for row in frozen:
        key = (row["source_root"], row["frame"])
        assert row["arm"] not in endpoints[key] and row["status"] == "OK"
        endpoints[key][row["arm"]] = row
    totals = defaultdict(Counter)
    for (_, frame), cells in endpoints.items():
        assert set(cells) == {"ordinary", "letter"}
        old, new = next(iter(routes[frame]))
        for name, use_letter in (("deployed", old), ("candidate", new), ("all_letter", True), ("all_ordinary", False)):
            row = cells["letter" if use_letter else "ordinary"]
            totals[name].update(n=1, generation_calls=row["requests"],
                                correct_product=int(row["product"] == {"object_first":"LETTER","quoted_assignment":"SUMMARY"}[frame]))
    return dict(original=original, constructed_frames=frames, archived_deliveries=totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    print(json.dumps(run(parser.parse_args().research), indent=2, sort_keys=True))
