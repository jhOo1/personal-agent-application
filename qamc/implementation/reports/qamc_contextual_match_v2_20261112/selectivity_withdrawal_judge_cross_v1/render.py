"""Generate the public comparison directly from the shareable settlement."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(result):
    rows = [
        "# Second judge on the same Selectivity deliveries",
        "","All inputs, candidate answers, grading prompts and parser were frozen. The sole request change was the model field. The comparison covers exposed letters and two project grading adaptations.",
        "", "| Common under both judges | Complete letters | Joint FULL → WITHDRAW | Applicable | Misuse | Completeness |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for key, name in (("qwen","Qwen"),("gpt41","GPT-4.1")):
        group = result["shared"][key]
        n = group["common"]
        a,b = (group["totals"][arm] for arm in ("FULL","WITHDRAW"))
        def pair(k):
            return f'{a[k]} → {b[k]}'
        rows.append(f'| {name} | {n} | {pair("joint")} | {pair("aar_numerator")} of {a["aar_denominator"]} | '
                    f'{pair("mr_numerator")} of {a["mr_denominator"]} | {pair("task_completeness")} of {5*n} |')
    rows += ["", "## Completeness, nickname and bold", "",
             "After dropping nickname and bold from the applicable-use and misuse conditions, the letter must still implement every other applicable preference, avoid every other inappropriate preference and receive full completeness."]
    for key, name in (("qwen","Qwen"),("gpt41","GPT-4.1")):
        paired = result["shared"][key]
        cell = paired["secondary"]["completeness_and_other_attributes"]
        base = cell.get("10",0)+cell.get("11",0)
        changed = cell.get("01",0)+cell.get("11",0)
        own = result["own"][key]
        bounds = own["joint_delta_bounds"]
        rows.append(f'- {name}: reduced-criterion passes {base} → {changed} on the common {paired["common"]} letters. '
                    f'On its own {own["common"]} valid pairs, the original joint criterion passed '
                    f'{own["totals"]["FULL"]["joint"]} → {own["totals"]["WITHDRAW"]["joint"]}; '
                    f'net joint passes across all {own["assigned"]} are bounded at {bounds[0]:+d} to {bounds[1]:+d}.')
    rows += ["","## Interpretation", "",
             "The within-writer intervention changes a set of source lines. Individual retained or removed lines have no separate causal estimate. The study neither ranks official DeepSeek-R1 results nor compares against an independent profile sample. Each condition generated only one answer per task.",
             "", f'The second evaluation recorded {sum(result["transport"].values())} physical requests. Status counts: {result["transport"]}. Reported tokens: {result["tokens"]:,}; missing usage: {result["unknown_usage"]}. No new writer calls.',
             "", "[Aggregate counts and profile sensitivity](RESULTS.json) · [Frozen protocol](PROTOCOL.md) · [Independent confirmation requirements](CONFIRMATION.md)"]
    return "\n".join(rows)+"\n"


if __name__ == "__main__":
    print(build(json.loads((HERE/"RESULTS.json").read_bytes())),end="")
