"""Audit short-judge serialization and explicit English glosses without changing any grades."""
from collections import Counter, defaultdict
import ast
import json
from pathlib import Path
import re
import subprocess
import sys

FIELDS = ("OPB", "UPB", "RII", "FM", "VG", "Judge")
REV = "0f8bce80a03e6b86426485264b14ae7de49cc8f9"


def audit(repo):
    src = subprocess.check_output(["git", "-C", str(repo / "literature/qamc_pa_v1/RPEval"),
                                   "show", REV + ":utils/utils.py"])
    fn, = [n for n in ast.parse(src).body if getattr(n, "name", "") == "safe_parse_json"]
    env = {"json": json, "re": re}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "published_parser", "exec"), env)
    parse = env["safe_parse_json"]
    archive = repo / "runs/qamc_contextual_match_v2_20261112/qamc_released_rubric_anchor_v1/private"
    rows = json.loads((archive / "SETTLED.json").read_bytes())["Released"]
    counts = Counter()
    pairs = defaultdict(Counter)
    for arms in rows.values():
        glosses = {}
        for arm in ("anchor", "rp"):
            r = arms[arm]
            assert r["status"] == "OK"
            text = r["answer"].strip()
            try:
                parse(text)
            except ValueError:
                counts["original_parser_failure"] += 1
            # A diagnostic slice of the raw text, never used as a replacement score.
            prefix = re.match(r"(?:```(?:json)?\s*)?", text, re.I).end()
            obj, end = json.JSONDecoder().raw_decode(text[prefix:])
            assert set(obj) == set(FIELDS) and all(type(v) is int and 0 <= v <= 5 for v in obj.values())
            assert parse(text[prefix:prefix+end]) == obj
            tail = text[prefix+end:].strip().removeprefix("```").strip()
            counts["complete_six_field_prefix_with_suffix"] += bool(tail)
            glosses[arm] = {}
            for field in FIELDS:
                match = re.search(r"\b" + field + r"\b[\s*:：]*[（(]([A-Za-z][A-Za-z -]+)[）)]", tail)
                if match:
                    glosses[arm][field] = " ".join(match[1].lower().split())
        for field in glosses["anchor"].keys() & glosses["rp"].keys():
            same = glosses["anchor"][field] == glosses["rp"][field]
            pairs[field]["same" if same else "different"] += 1
    return dict(paired_tasks=len(rows), responses=counts, explicit_english_gloss_pairs=pairs)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
