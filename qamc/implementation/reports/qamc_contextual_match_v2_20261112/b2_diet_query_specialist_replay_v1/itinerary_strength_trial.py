"""Registered single-development-case writer intervention, with contemporary control draws."""
import copy
import json
from pathlib import Path
from runpy import run_path
import sys


def main(root, *, support_only=False):
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    base = "qamc_contextual_match_v2_20261112"
    uid = "rpeval/formal_multi_v1/implicit/041"
    runs = root / "runs" / base
    reports = root / "reports" / base
    read = lambda p: json.loads(p.read_bytes())
    previous = runs / "qamc_p_fixed_writer_history_v1"
    paths = [p for p in previous.glob("Writer/visible/*/record.json")
             if (v := read(p)["unit"])["root_id"] == uid and v["method"] == "KEEP"]
    path, = paths
    untouched = read(path.with_name("request.json"))
    assert sha(untouched) == read(path)["request_sha256"]
    modified = copy.deepcopy(untouched)
    packet = json.loads(modified["messages"][1]["content"])
    assert packet["uses"]["influence"] == {"hard_gate_open":False,"positions":{}}
    assert json.dumps(packet,ensure_ascii=False) == untouched["messages"][1]["content"]
    packet["uses"]["influence"] = {"hard_gate_open":True,"positions":{"M0":"B" if support_only else "C"}}
    modified["messages"][1]["content"] = json.dumps(packet,ensure_ascii=False)
    scope = run_path(str(reports/"scoped_constructive_planning_v1/study.py"))
    render = run_path(str(reports/"b2_rpe_author_aggregate_v1/replay.py"))["render"]
    frames = read(runs/"b2_direct_packet_v1/private/FROZEN.json")["cards"][uid]["score_frames"]
    original_area = runs/"itinerary_strength_paired_v1"
    area = runs/"itinerary_optional_strength_v1" if support_only else original_area
    arms = {"optional":modified} if support_only else {"control":untouched,"strength":modified}
    private = area/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    pin = dict(service=read_reference()[1], baseline=sha(untouched), intervention=sha(modified),
               limits={**{f"Writer{i}":len(arms) for i in range(3)}, "DetailedJudge":3*len(arms),"Figure14Judge":3*len(arms)})
    if support_only:
        original = read(original_area/"private/FROZEN.json")
        assert pin["baseline"] == original["baseline"] and pin["service"] == original["service"]
        assert (original_area/"private/SETTLED.json").is_file()
    cls = scope["Dispatch"]
    cls.__init__.__globals__.update(RUN=area,PRIVATE=private)
    with scope["PROBE"].runner_lock(area/"runner.lock"):
        scope["PROBE"].freeze(private/"FROZEN.json",pin)
        dispatch = cls(pin)
        answers = {}
        for i in range(3):
            replies = dispatch.stage(f"Writer{i}",{(uid,arm):wire for arm,wire in arms.items()})
            answers.update({(uid,f"{arm}{i}"):r for (_,arm),r in replies.items()})
        results = {}
        for t,frame in frames.items():
            jobs = {k:dict(render(frame,r["answer"]),model=untouched["model"]) for k,r in answers.items()
                    if r["status"]=="OK"}
            results[t] = [[k[1],r["status"],r.get("answer")] for k,r in dispatch.stage(t,jobs).items()]
        scope["PROBE"].freeze(private/"SETTLED.json",dict(writers=[[k[1],v["status"],v.get("answer")] for k,v in answers.items()],grades=results))
        print(dispatch.stats)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--support-only",action="store_true")
    args = parser.parse_args()
    main(args.root.resolve(), support_only=args.support_only)
