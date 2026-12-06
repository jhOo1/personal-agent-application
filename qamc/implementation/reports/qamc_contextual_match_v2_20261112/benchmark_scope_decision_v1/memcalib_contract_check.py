"""Exercise pinned MemCalib prompt, parser and metric on one train row, without an API."""
import ast
from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import sys
from typing import Iterable


def check(code, row_path):
    data = run_path(str(code / "data.py"))
    judge = run_path(str(code / "judge.py"))
    row = json.loads(row_path.read_bytes().splitlines()[0])
    data["validate_record"](row)
    record = data["compact_record"](row, memory_representation="memory_text")
    messages = data["build_messages"](record)
    altered = deepcopy(record)
    for atom in altered["memories"]:
        atom.update(u_star="hidden sentinel", usage_rubric={"unused": True}, text="hidden atom")
    assert data["build_messages"](altered) == messages
    answer = "Synthetic parser input."
    payload = json.loads(judge["judge_messages"](record, answer)[1]["content"])
    assert len(payload["atomic_rubrics"]) == len(record["memories"])
    ratings = [dict(atom_id=a["atom_id"], u_star=a["u_star"], predicted_usage_level=a["u_star"],
                    evidence_quote="", reason="synthetic") for a in record["memories"]]
    parse = judge["parse_judgment"]
    parsed = parse(record, json.dumps({"atom_judgments": ratings}))
    assert len(parsed["judgments"]) == len(ratings)
    try:
        parse(record, json.dumps({"atom_judgments": ratings[:-1]}))
    except ValueError:
        pass
    else:
        raise AssertionError("Incomplete atom coverage accepted")
    # Only load the pure aggregate function; the training telemetry imports Torch and veRL.
    tree = ast.parse((code / "metrics.py").read_text())
    fn, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "sample_level_calibration_metrics"]
    namespace = {"Iterable": Iterable}
    exec(compile(ast.Module([fn], []), "metrics.py", "exec"), namespace)
    result = namespace[fn.name]([1, -1])
    assert result["memcalib_scs_rho_0_5"] == .25 and result["memcalib_exact"] == 0
    return {"train_records_checked": 1, "atoms_checked": len(ratings), "blocks_checked": len(record["memory_blocks"]),
            "actor_invariant_to_hidden_fields": True, "incomplete_judgment_rejected": True,
            "synthetic_one_over_one_under_scs": .25, "synthetic_one_over_one_under_exact": 0}


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
