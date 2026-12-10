"""Complete the two grading columns on existing answers from the 34-task panel."""
import argparse
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PAIRED = run_path(str(BASE / "rpeval_generative_quality_regrade_v1/paired_grader_sensitivity.py"))
GATE = run_path(str(BASE / "integrated_external_league_v1/fresh_memgate.py"))
TRIAL = PAIRED["TRIAL"]
FIG = TRIAL["FIGURE"]
ARMS = (*PAIRED["ARMS"], "MEMGATE")
stage = TRIAL["score_stage"]
read = TRIAL["READ"]


def complete(research, execute):
    cards, answers, _, gpt = PAIRED["reconstruct"](research)
    service, gate_cards, _, gate_wires, _ = GATE["matched_panel"](research)
    assert cards.keys() == gate_cards.keys()
    root = research / "runs" / BASE.name
    old = root / "rpeval_generative_quality_regrade_v1/private"
    assert service == read(old / "FROZEN.json")["service"]
    directory = root / HERE.name / "private"
    os.umask(0o077)
    directory.mkdir(parents=True, exist_ok=True)
    # Limit archive inspection to old scoring studies with exposed panel answers.
    stage.__globals__.update(HERE=HERE, ARCHIVES=(*TRIAL["ARCHIVES"],
        "rpeval_glm52_half_panel_v1", "figure17_memgate_wide_v1", "rpe_memgate_bridge_v1",
        "rpe_memgate_matched_actor_v1", "rpe_memgate_language_wide_v1", "memgate_judge_supplement_v1"))
    aggregate = {}
    with TRIAL["lock"](directory / "runner.lock"):
        for name, model in (("GPT", "gpt-4.1"), ("GLM", "glm-5.2")):
            jobs = []
            for uid, card in cards.items():
                for arm in ARMS:
                    if name == "GPT" and arm != "MEMGATE":
                        continue  # All eight existing fields were verified in reconstruct().
                    wire = (dict(gate_wires[uid, FIG], model=model) if arm == "MEMGATE"
                            else TRIAL["wire_for"](card, FIG, answers[uid, arm], model))
                    jobs.append((uid, arm, wire))
            reg = {"service": service, "model": model, "study": HERE.name,
                   "roster": TRIAL["sha"]([(u, a, TRIAL["sha"](w)) for u, a, w in jobs]),
                   "fixed_code": TRIAL["sha"](Path(__file__).read_bytes())}
            TRIAL["freeze"](directory / (name + "_plan.json"), reg)
            scores = {u: (dict(gpt[u]) if name == "GPT" else {}) for u in cards}
            receipts, first = stage(root, directory, reg, name, FIG, cards, jobs, execute)
            for u, a, _ in jobs:
                scores[u][a] = TRIAL["validated"](receipts[u,a]["doc"], FIG, cards[u]["positions"])
            ledgers = {"original_wire": first}
            # One explicit recovery for failed deliveries, then a format-only
            # clarification for delivered replies with missing rubric fields.
            for tag in ("Delivery", "Format"):
                if tag == "Delivery":
                    pending = [(u,a,w) for u,a,w in jobs if receipts[u,a]["status"] != "OK"]
                else:
                    pending = [(u,a,TRIAL["clarify"](w)) for u,a,w in jobs
                               if receipts[u,a]["status"] == "OK" and None in scores[u][a].values()]
                follow, ledger = stage(root, directory, reg, name + tag, FIG, cards, pending, execute)
                ledgers[tag] = ledger
                for (u,a), receipt in follow.items():
                    extra = TRIAL["validated"](receipt["doc"], FIG, cards[u]["positions"])
                    for metric, value in extra.items():
                        if scores[u][a][metric] is None:
                            scores[u][a][metric] = value
                    if tag == "Delivery":
                        receipts[u,a] = receipt
            metrics = {}
            for metric in TRIAL["METRICS"]:
                common = [u for u in cards if all(scores[u][a][metric] is not None for a in ARMS)]
                metrics[metric] = {"tasks":len(common),
                    "denominator":sum(cards[u]["positions"] for u in common) if metric == "Micro" else len(common),
                    "totals":{a:sum(scores[u][a][metric] for u in common) for a in ARMS}}
            aggregate[model] = {"verified_previous_slots": 136 if name == "GPT" else 0,
                                "ledger":ledgers,"fieldwise":metrics}
            TRIAL["freeze"](directory / (name + "_scores.json"), scores)
            print(model, "common tasks", metrics["Micro"]["tasks"], flush=True)
        result = {"assigned_tasks":len(cards),"positions":sum(c["positions"] for c in cards.values()),
                  "writer_calls":0,"models":aggregate}
        TRIAL["freeze"](directory / "SETTLED.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("run", "replay"))
    args = parser.parse_args()
    complete(args.research.resolve(), args.action == "run")
