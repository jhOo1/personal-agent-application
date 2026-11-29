"""Compare the public replication instruction with each of the 14 archived rubric wires."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

REV = "cef2c8a2432b015134491911facdca1839d48a1c"
SOURCE = "prompts/rubric_informed.txt"
SHA = "b0f0540dc21b65e97a9579db597f67c4a4c17fbf93a1c58abf7eab9801339a76"


def tokens(text):
    return re.findall(r"[^\W_]+",text.casefold())


def verify(private, external):
    data = subprocess.check_output(["git","-C",str(external),"show",f"{REV}:{SOURCE}"])
    assert hashlib.sha256(data).hexdigest()==SHA
    instruction = data.decode().strip()
    words = tokens(instruction)
    family = Path(__file__).resolve().parent.parent.name
    freeze = private/"runs"/family/"persist_matched_policy_deployment_v1/private/FREEZE.json"
    roster = {s for pair in json.loads(freeze.read_bytes())["pairs"] for s in pair}
    observations = {}
    for p in sorted((private/"reports"/family/"persist_author_controls_v2/waves").glob("*.json")):
        for row in json.loads(p.read_bytes())["rows"]:
            src = row["uid"].split("/")[-1][:8]
            if src not in roster or row["method"]!="PB_RUBRIC":
                continue
            system = row["actor_request"]["messages"][0]["content"]
            start = system.index("Memory Usage Guidelines")
            match = tokens(system[start:])[:len(words)]==words
            assert observations.setdefault(src,match)==match
    assert set(observations)==roster and len(roster)==14 and all(observations.values())
    return {"reference_revision":REV,"instruction_sha256":SHA,"words":len(words),"matched":len(observations)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("private_research_repo",type=Path)
    p.add_argument("external_git_checkout",type=Path)
    args=p.parse_args()
    print(json.dumps(verify(args.private_research_repo,args.external_git_checkout),indent=2))
