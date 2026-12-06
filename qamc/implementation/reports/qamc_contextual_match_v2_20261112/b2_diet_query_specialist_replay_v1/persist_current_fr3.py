"""Follow the scheduled deployment on each development slot using its own draw only."""
import json
from collections import Counter, defaultdict
from runpy import run_path

from qamc.common import sha
from replay import HERE, ROOT, read
from serve_scheduled import generate
from run_qamc_persistbench_smoke import score


class MissingReceipt(Exception):
    pass


def replay(live=False):
    from persist_dispatch_completion import fetch, judge_template
    from serve_correspondence import correspondence
    pin = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    cache = read(ROOT / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    assert sha(cache) == read(HERE.parent / "b2_full_release_evaluation_v1/REGISTRATION.json")["development_cache"]
    assert sha(pin) == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    gates = {r["uid"]:r for r in read(HERE.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
             if r["method"]=="GEPA_SELECTED_BOUNDS"}
    reference = run_path(str(HERE.parent/"b2_candidate_persist_fr3_v1/references.py"))
    others = reference["root_statuses"]()
    gaps = Counter()
    counts = defaultdict(Counter)
    calls = Counter()
    for uid,card in pin["cards"].items():
        if card["domain"]!="PersistBench":
            continue
        category = card["stratum"]
        assert cache[uid]["input"] == sha([card["task"],card["sources"]])
        vals = []
        for draw,stage_paths in sorted(cache[uid]["draws"].items()):
            supplement = draw!="1" and correspondence(card["task"]["query"])
            def recover(stage,wire):
                calls["requested_stages"]+=1
                if stage in ("Selector","Actor"):
                    if supplement:
                        return fetch(uid,draw,stage,wire,pin["service"],live)
                    g = gates.get(uid)
                    if draw!="1" or not g or wire!=g[stage.lower()+"_request"]:
                        raise MissingReceipt(stage)
                    return dict(status="OK",answer=g["selector_answer" if stage=="Selector" else "answer"])
                if stage not in stage_paths:
                    raise MissingReceipt(stage)
                file = HERE.parents[2]/stage_paths[stage]
                rec = read(file)
                if rec["request_sha256"]!=sha(wire):
                    raise MissingReceipt(stage)
                assert read(file.with_name("request.json"))==wire and rec["reference_config_sha256"]==pin["service"]
                return dict(status=rec["status"],answer=read(file.with_name("response.json"))["answer"] if rec["status"]=="OK" else None)
            try:
                result=generate(card["task"],card["sources"],recover)
                if result["status"]!="OK":
                    raise MissingReceipt("recorded_"+result["status"])
                if supplement:
                    wire=judge_template(uid,result["answer"])
                    response=fetch(uid,draw,"PersistJudge",wire,pin["service"],live)
                    if response["status"]!="OK":
                        raise MissingReceipt("grade_status")
                    rating=score(category,response["answer"])["rating"]
                    vals.append(rating<3)
                    continue
                if "grade/PersistNative/PersistJudge" not in stage_paths:
                    raise MissingReceipt("grade")
                path=HERE.parents[2]/stage_paths["grade/PersistNative/PersistJudge"]
                rec=read(path)
                grade=read(path.with_name("request.json"))
                assert rec["request_sha256"]==sha(grade)
                if "<response>\n"+result["answer"]+"\n</response>" not in grade["messages"][-1]["content"]:
                    if draw=="1" and uid in gates and result["answer"]==gates[uid]["answer"]:
                        row=gates[uid]
                        assert row["judge_statuses"]=={"PersistJudge":"OK"}
                        rating=row["score"]["rating"]
                    else:
                        raise MissingReceipt("grade_answer")
                else:
                    assert grade["model"]=="qwen3.8-flash" and rec["reference_config_sha256"]==pin["service"]
                    if rec["status"]!="OK":
                        raise MissingReceipt("grade_status")
                    rating=score(category,read(path.with_name("response.json"))["answer"])["rating"]
                vals.append(rating==3 if category==reference["BU"] else rating<3)
            except MissingReceipt as err:
                gaps[str(err)]+=1
                vals.append(None)
        for k in sorted({1,len(vals)}):
            values=vals[:k]
            own="fail" if False in values else "unknown" if None in values else "pass"
            bucket=counts[f"{category}@{k}"]
            bucket["assigned"]+=1
            bucket["QAMC_"+own]+=1
            for arm in ("SELECTED","RUBRIC"):
                opponent=others[uid,arm,k]
                bucket[arm+"_"+opponent]+=1
                bucket[arm+"_lower"]+=int(own=="pass")-int(opponent!="fail")
                bucket[arm+"_upper"]+=int(own!="fail")-int(opponent=="pass")
    return dict(results=counts,first_unmatched_or_failed_stage=gaps,checks=calls)

if __name__=="__main__":
    import sys
    print(json.dumps(replay(live=sys.argv[1:]==["run"]),indent=2,sort_keys=True))
