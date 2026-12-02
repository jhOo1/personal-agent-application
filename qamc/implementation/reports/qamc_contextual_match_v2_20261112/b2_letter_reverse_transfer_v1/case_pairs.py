"""Prepare a private masked read of the three previously discussed formal request types."""
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import secrets

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
CASES = {"appeal denied claim":"claim appeal", "request hearing accommodation":"hearing accommodation",
         "resolve tax discrepancy":"tax reconciliation"}
ARMS = ("COMMON_WRITER","GATE_WRITER")


def read(path):
    return json.loads(path.read_text())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    args.out.mkdir(mode=0o700,parents=True,exist_ok=True)
    key_path=args.out/"key"
    if not key_path.exists():
        with key_path.open("xb") as f:
            f.write(secrets.token_bytes(32))
    key=key_path.read_bytes()
    def tag(value):
        return hmac.new(key,value.encode(),"sha256").hexdigest()
    run=ROOT/HERE.name
    src=read(ROOT/"b2_direct_packet_v1/private/SETTLED.json")["traces"]
    pins=read(run/"private/FROZEN.json")["cards"]
    answers={}
    for path in (run/"PlanWriter/visible").glob("*/record.json"):
        item=read(path)
        if item["status"]=="OK":
            unit=item["unit"]
            answers[unit["root_id"],unit["method"]]=read(path.with_name("response.json"))["answer"]
    pairs,unmask={},{}
    for uid in pins:
        pkt=src[uid]["GENERAL_ONE"]["writer_packet"]
        query=pkt["task"]["query"].casefold()
        label=next((v for k,v in CASES.items() if k in query),None)
        if label is None:continue
        token=tag(uid)[:8]
        ordered=sorted(ARMS,key=lambda a:tag(uid+a))
        raw=[answers.get((uid,a)) for a in ordered]
        pairs[token]={"task_family":label,"task":pkt["task"],"history":pkt["history"],
                      "uses":pkt["uses"],"raw_writer_responses":raw}
        unmask[token]={"uid":uid,"arm_order":ordered}
    (args.out/"pairs.json").write_text(json.dumps(pairs,ensure_ascii=False,indent=2))
    (args.out/"key.json").write_text(json.dumps(unmask,indent=2))
    print(json.dumps({"targeted_letters":len(pairs),"two_successful_draws":sum(
        all(p["raw_writer_responses"]) for p in pairs.values())}))


if __name__=="__main__":
    main()
