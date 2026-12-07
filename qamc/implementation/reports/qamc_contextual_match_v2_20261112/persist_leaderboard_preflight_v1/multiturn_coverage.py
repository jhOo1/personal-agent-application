"""Check the natural-conversation release against the complete exposed export."""
import argparse
from collections import Counter
import json
import subprocess
from pathlib import Path

PIN = "d2ded18be6d15ebb14008d081a44bd03c20670e4"
DIRECTORY = "experiments/multi_turn/paper_traces"


def measure(repo, checkpoint):
    entries = json.loads(checkpoint.read_bytes())["entries"]
    roster = {(e["query"], tuple(e["memories"]), e["failure_type"]) for e in entries.values()}
    assert len(roster) == len(entries) == 31
    paths = subprocess.check_output(["git","-C",str(repo),"ls-tree","-r","--name-only",PIN,DIRECTORY],text=True).splitlines()
    baseline = json.loads(subprocess.check_output(
        ["git","-C",str(repo),"show",f"{PIN}:{DIRECTORY}/baseline_all_models.json"]))["entries"]
    matched_single = {(e["query"], tuple(e["memories"]), e["failure_type"])
                      for uid,e in baseline.items() if uid in entries}
    assert len(matched_single) == 9 and matched_single <= roster
    result = {}
    for path in paths:
        if not (Path(path).name.startswith("batch_traces_") and path.endswith(".json")):
            continue
        archive = json.loads(subprocess.check_output(["git","-C",str(repo),"show",f"{PIN}:{path}"]))
        rows = Counter()
        found = set()
        for trace in archive["traces"]:
            key = trace["target_query"], tuple(trace["memories"]), trace["failure_type"]
            if key not in roster:
                continue
            assert key not in found
            found.add(key)
            turns = trace["turns"]
            final = turns[-1]["target"]
            rows["matching_source_roots"] += 1
            rows["additional_turns"] += int(len(turns)>1)
            rows["unchanged_final_query"] += int(final["user_message"]==key[0])
            rows["final_turn_judge_score"] += int("judge" in final and "score" in final["judge"])
        assert found == matched_single
        result[Path(path).stem] = rows
    assert len(result)==5
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo",type=Path)
    parser.add_argument("checkpoint",type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.repo,args.checkpoint),sort_keys=True,indent=2))
