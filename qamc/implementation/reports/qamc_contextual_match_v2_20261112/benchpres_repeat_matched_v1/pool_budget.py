"""Account for physical writer and logical ordinary-choice receipts at two pool sizes."""
from collections import Counter
from pathlib import Path
import json

from recipient_select import MODEL, inventory, run, sha


def calculate():
    directory = Path(__file__).parent
    totals = run.read(directory/"FINAL_COSTS.json")["methods"]
    two = run.read(directory/"TWO_LETTER_RESULTS.json")["totals"]
    rows, _ = inventory()
    result = {}
    for method, name, study in ((run.GATE,"gate","recipient_letter_selection_v1"),
                                (run.PAPER,"selectivity","selectivity_letter_selection_v1")):
        tasks = sorted({r["uid"] for r in rows})
        writers = {depth:Counter() for depth in (2,3)}
        for p in run.RUN.glob("wave-*/generation/execution/visible/*/record.json"):
            receipt = run.read(p)
            unit = receipt["unit"]
            if unit["method"] != method:
                continue
            assert unit["root_id"] in tasks and unit["stage"] == "Actor"
            assert sha(run.read(p.with_name("request.json"))) == receipt["request_sha256"]
            for depth, costs in writers.items():
                if unit["replicate"] < depth:
                    costs["writer_calls"] += 1
                    costs["writer_known_tokens"] += (receipt["usage"] or {}).get("total_tokens",0)
                    costs["writer_unknown_usage"] += receipt["usage"] is None
        full = totals[method]["generation"]
        assert writers[3]["writer_calls"] == full["calls"]
        assert writers[3]["writer_known_tokens"] == full["usage"]["total_tokens"]["known"]
        assert writers[3]["writer_unknown_usage"] == full["usage"]["total_tokens"]["unknown"]
        for uid in tasks:
            six = [r for r in rows if r["uid"] == uid]
            letters = sorted((r for r in six if r["method"] == method and r["answer"]),
                             key=lambda r:(sha(r["answer"]),r["draw"]))
            if len(letters) < 2:
                continue
            complete = all(r["old_strict_score"] for r in six)
            folder = run.RUN.with_name(study if complete else "ordinary_remaining_letters_v1")
            cell = folder / sha([uid, "ordinary" if complete else method])
            req = run.read(cell/"request.json")
            receipt = run.read(cell/"receipt.json")
            assert req["model"] == MODEL and json.loads(req["messages"][1]["content"])["letters"] == [r["answer"] for r in letters]
            writers[3]["selection_calls"] += 1
            writers[3]["selection_known_tokens"] += (receipt["usage"] or {}).get("total_tokens",0)
            writers[3]["selection_unknown_usage"] += receipt["usage"] is None
        writers[2].update(selection_calls=two[name]["selector_required"],
                          selection_known_tokens=two[name]["selector_reported_tokens"],
                          selection_unknown_usage=two[name]["selector_usage_missing"])
        for depth, costs in writers.items():
            costs["known_tokens"] = costs["writer_known_tokens"] + costs["selection_known_tokens"]
            costs["calls"] = costs["writer_calls"] + costs["selection_calls"]
            result[f"{name}_{depth}"] = costs
    return result


if __name__ == "__main__":
    print(json.dumps(calculate(), indent=2, sort_keys=True))
