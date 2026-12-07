"""Offline parser cross-check on newly requested short-template judgments."""
import ast
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

from qamc.common import parse_object

repo = Path(sys.argv[1]).resolve()
study = Path(__file__).resolve().parent
release = repo / "literature/qamc_pa_v1/RPEval"
revision = "0f8bce80a03e6b86426485264b14ae7de49cc8f9"
source = subprocess.check_output(
    ["git", "-C", str(release), "show", f"{revision}:utils/utils.py"], text=True
)
function, = [node for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef) and node.name == "safe_parse_json"]
env = {"json": json, "re": re}
exec(compile(ast.Module(body=[function], type_ignores=[]), "utils/utils.py", "exec"), env)

def fields(parser, reply):
    try:
        parsed = parser(reply)
        return tuple(parsed[key] for key in ("OPB", "UPB", "RII", "FM", "VG", "Judge"))
    except (TypeError, KeyError, ValueError, AttributeError):
        return None

run = repo / "runs" / study.parent.name / study.name
manifest_files = sorted((run / "private").glob("Short*MANIFEST.json"))
assert manifest_files
expected = sum(len(json.loads(f.read_bytes())["units"]) for f in manifest_files)
counts = Counter()
for record in sorted(run.glob("Short*/visible/*/record.json")):
    metadata = json.loads(record.read_bytes())
    if metadata["status"] != "OK":
        counts["transport_missing"] += 1
        continue
    reply = json.loads(record.with_name("response.json").read_bytes())["answer"]
    project = fields(parse_object, reply)
    author = fields(env["safe_parse_json"], reply)
    if project != author:
        counts["different"] += 1
    elif project is None:
        counts["both_missing"] += 1
    else:
        counts["same_six_fields"] += 1
assert sum(counts.values()) == expected
print(json.dumps(counts, indent=2))
