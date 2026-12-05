"""Exercise both serving entries on development inputs with the record list cleared."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from empty_inventory import EMPTY_SELECTION, generate
from serve_scheduled import generate as previous
from qamc.common import sha


def run(research):
    name = "qamc_contextual_match_v2_20261112"
    frozen = json.loads((research/"runs"/name/"b2_direct_packet_v1/private/FROZEN.json").read_bytes())
    expected = json.loads((research/"reports"/name/"b2_direct_packet_v1/REGISTRATION.json").read_bytes())
    assert sha(frozen) == expected["freeze"]
    by_domain = defaultdict(Counter)
    for card in frozen["cards"].values():
        counts = by_domain[card["domain"]]
        counts["tasks"] += 1
        counts["originally_empty"] += card["sources"] == []
        def trace(fn):
            sequence, final = [], []
            def transport(stage, wire):
                sequence.append(stage)
                if stage in ("Writer", "Actor"):
                    final.append((stage, wire))
                    return {"status":"OK", "answer":"Test delivery."}
                if stage == "Selector":
                    return {"status":"OK", "answer":EMPTY_SELECTION}
                if stage == "ExtensionRoute":
                    return {"status":"OK", "answer":'{"active":["grounding"]}'}
                raise ValueError(f"Unexpected stage {stage}")
            result = fn(card["task"], [], transport)
            assert result["status"] == "OK" and len(final) == 1
            return sequence, final, result["answer"]
        old, new = trace(previous), trace(generate)
        assert old[1:] == new[1:] and new[0] == old[0][1:]
        counts["previous_calls"] += len(old[0])
        counts["candidate_calls"] += len(new[0])
        counts["identical_writer_requests"] += 1
    return by_domain


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    print(json.dumps(run(parser.parse_args().research), indent=2, sort_keys=True))
