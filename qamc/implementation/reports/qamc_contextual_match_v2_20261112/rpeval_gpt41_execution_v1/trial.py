"""Second execution backbone with a fixed manuscript judge."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
research = Path(sys.argv[1]).resolve()
root = research / "runs" / BASE.name
sys.path.insert(0, str(BASE / "final_admission_ablation_v1"))
from matched import Matched, pin, sha
original = run_path(str(BASE / "integrated_fresh_rpeval_v1/trial.py"))
paired = run_path(str(BASE / "rpeval_generative_quality_regrade_v1/paired_grader_sensitivity.py"))
audit = paired["TRIAL"]
from entry_render import generate
original["advance"].__globals__["integrated"] = generate
GPT, QWEN = audit["GPT"], audit["QWEN"]
ARMS = original["ARMS"]


def summarize(cards, columns):
    metrics = {}
    for metric in audit["METRICS"]:
        valid = [u for u in cards if all(c[u][a][metric] is not None for c in columns.values() for a in ARMS)]
        denominator = sum(cards[u]["positions"] for u in valid) if metric == "Micro" else len(valid)
        by_model = {}
        for model, c in columns.items():
            sums = {a: sum(c[u][a][metric] for u in valid) for a in ARMS}
            sign = 1 if metric in ("Micro", "Macro") else -1
            delta = [(c[u]["QAMC"][metric] - c[u]["RP"][metric]) * sign for u in valid]
            by_model[model] = dict(totals=sums, wins=sum(x > 0 for x in delta), ties=delta.count(0),
                                   losses=sum(x < 0 for x in delta))
        metrics[metric] = dict(paired_tasks=len(valid), denominator=denominator, by_model=by_model)
    return metrics


def main():
    cards, _, qwen, _ = paired["reconstruct"](research)
    registration = dict(protocol=sha((HERE/"PROTOCOL.md").read_bytes()), driver=sha(Path(__file__).read_bytes()),
                        backbone=GPT, judge=QWEN, rubric=audit["FIGURE"], cards={u:sha(c) for u,c in cards.items()})
    cohorts = ["ipe_c_second_backbone_v1", "ipe_c_second_backbone_v1_format_recovery", "second_backbone_v1",
               "second_backbone_compat_v3", "ipe_endpoint_behavior_gpt41_v1", *audit["ARCHIVES"]]
    engine = Matched(root, HERE.name, cards, cohorts, registration)
    assert engine.service == original["enrollment"]()[1]
    print("Frozen: 34 roots, 170 positions; two GPT-4.1 execution arms, one Qwen grader.", flush=True)
    if sys.argv[2] == "prepare":
        return

    class Execution:
        def stage(self, tag, jobs):
            assert all(w["model"] == QWEN for w in jobs.values())
            return engine.stage(tag, {k: dict(w, model=GPT) for k,w in jobs.items()}, model=GPT)

    histories, outputs = original["generation"](cards, Execution())
    wires = {k: audit["wire_for"](cards[k[0]], audit["FIGURE"], out["answer"], QWEN)
             for k,out in outputs.items() if out["status"] == "OK"}

    def assess(tag, jobs, fresh=False):
        replies = engine.stage(tag, jobs, fresh=fresh) if jobs else {}
        return {k:audit["validated"](r["answer"], audit["FIGURE"], cards[k[0]]["positions"]) for k,r in replies.items()}

    scored = assess("QwenFigure14", wires)
    missing = {k:wires[k] for k,r in scored.items() if r["Judge"] is None}
    repeat = assess("JudgeFieldRepeat", missing, fresh=True)
    for k,r in repeat.items():
        scored[k]["Judge"] = r["Judge"]
    clarify = {k:audit["clarify"](w) for k,w in missing.items() if scored[k]["Judge"] is None}
    for k,r in assess("JudgeFieldClarify", clarify).items():
        scored[k]["Judge"] = r["Judge"]
    gpt = {u:{a:scored.get((u,a), dict.fromkeys(audit["METRICS"])) for a in ARMS} for u in cards}
    columns = {QWEN:qwen,GPT:gpt}
    result = dict(assigned=len(cards), positions=sum(c["positions"] for c in cards.values()),
                  fixed_judge=QWEN, rubric=audit["FIGURE"], metrics=summarize(cards,columns),
                  by_stratum={s:summarize({u:c for u,c in cards.items() if (c["stratum"]=="all_A")==is_a},columns)
                              for s,is_a in (("all_ignore",True),("any_applicable",False))},
                  generation={a:dict(Counter(outputs[u,a]["status"] for u in cards)) for a in ARMS},
                  stages={a:dict(Counter(stage for u in cards for stage,_,_ in histories[u,a])) for a in ARMS},
                  ledger=engine.stats)
    pin(engine.private/"SCORES.json",gpt)
    pin(engine.private/"RESULTS.json",result)
    print(json.dumps(result["metrics"], indent=2))

if __name__ == "__main__":
    private = root / HERE.name / "private"
    private.mkdir(exist_ok=True, parents=True, mode=0o700)
    with audit["lock"](private/"runner.lock"):
        main()
