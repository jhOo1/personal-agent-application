"""Summarize only reported numeric reasoning usage of three archived Actor runs."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name
ARCHIVES = {
    "BenchPreS Strong Gate Qwen": ("bench_fixed_gate_actor_v1", "Actor*_qwen*/visible/*/record.json", 39),
    "PersistBench matched Actor": ("persist_breadth_live_competition_v1", "D*Actor/visible/*/record.json", 203),
    "RPEval contract crossover": ("rpe_generation_contract_crossover_v1", "ContractActor/visible/*/record.json", 214),
}


def get_usage(receipt):
    extra = receipt.get("usage_numeric_details") or {}
    reasoning = (extra.get("completion_tokens_details") or {}).get("reasoning_tokens")
    completion = (receipt.get("usage") or {}).get("completion_tokens")
    if type(reasoning) is int and type(completion) is int and 0 <= reasoning <= completion:
        return reasoning
    return None


def summarize():
    output = {}
    for label, (run, pattern, allocation) in ARCHIVES.items():
        receipts = [json.loads(p.read_bytes()) for p in (RUNS / run).glob(pattern)]
        if len(receipts) != allocation:
            raise ValueError(f"{run} archive has {len(receipts)} receipts, expected {allocation}")
        observed = defaultdict(list)
        for r in receipts:
            if r["status"] == "OK":
                observed[r["unit"]["method"]].append(get_usage(r))
        arms = {}
        for method, results in observed.items():
            known = [reasoning for reasoning in results if reasoning is not None]
            arms[method] = {
                "ok": len(results), "reported": len(known),
                "min": min(known) if known else None, "median": median(known) if known else None,
                "max": max(known) if known else None,
                "above_1024": sum(amount > 1024 for amount in known),
                "above_4096": sum(amount > 4096 for amount in known),
            }
        output[label] = {
            "archive": run, "physical": allocation,
            "states": Counter(r["status"] for r in receipts), "arms": arms,
        }
    return output


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
