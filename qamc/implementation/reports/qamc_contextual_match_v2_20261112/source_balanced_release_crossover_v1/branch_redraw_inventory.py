"""Find exact ordinary-writer draws for the three positive development cases."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
from qamc.common import parse_object, sha

here = Path(__file__).resolve().parent
src = run_path(str(here/"driving_goals.py"))
study = src["study"]
read = study["read"]
root = study["root"]
positive = set()
for f in (root/"source_balanced_goal_scope_v1/Audit").glob("visible/*/record.json"):
    record = read(f)
    if record["unit"]["method"] == "forward" and parse_object(read(f.with_name("response.json"))["answer"]).get("relaxed") == "yes":
        positive.add(record["unit"]["root_id"])
assert len(positive) == 3
catalog = [here.name, "fixed_actor_resampling_rpeval_v1", "goal_preserving_substitution_v1",
           "dominant_packet_contrast_v1", "dominant_packet_remainder_v1",
           "dominant_source_rescue_v1", "qamc_p_fixed_writer_history_v1",
           "figure17_memgate_wide_v1", "release_prompt_external_triplets_v1",
           "empty_writer_residuals_v1"]
rows = []
for uid in sorted(positive):
    w = src["archive"]["wires"][uid]
    h = sha(w)
    answer = src["archive"]["writers"][h]["answer"]
    result = subprocess.run(["rg","--files-with-matches","--no-ignore","-F",h,"-g","record.json",
                             *[str(root/n) for n in catalog if (root/n).is_dir()]],
                            capture_output=True, text=True)
    if result.returncode not in (0,1):
        raise RuntimeError(result.stderr)
    hits, unique = 0, set()
    for line in result.stdout.splitlines():
        f = Path(line)
        r = read(f)
        if r["request_sha256"] == h and r["reference_config_sha256"] == study["service"] and r["status"] == "OK":
            assert read(f.with_name("request.json")) == w
            hits += 1
            text = read(f.with_name("response.json"))["answer"]
            unique.add(sha(text))
    rows.append(dict(exact_receipts=hits,distinct_answers=len(unique),distinct_from_incumbent=len(unique-{sha(answer)})))
print(json.dumps(dict(scanned=[n for n in catalog if (root/n).is_dir()],rows=rows),indent=2))
