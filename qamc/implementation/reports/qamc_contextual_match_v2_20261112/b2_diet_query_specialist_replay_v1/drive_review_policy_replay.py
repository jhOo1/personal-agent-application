"""Audit the actual QAMC-P writer requests on both sides of the frozen 24-family review."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from deployment_cost import measure
from replay import ROOT, read
from qamc.common import sha
from serve_correspondence import generate


def main(key):
    here = Path(__file__).resolve().parent
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    ids = sorted(u for u,c in cards.items() if c["domain"]=="RPEval")
    pairs = read(here.parent/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    archive = read(here/"ANCHOR_DEVELOPMENT_ROWS.json")
    multiplicity = Counter((r["task"],r["task_history"]) for r in archive)
    telemetry = {(r["task"],r["task_history"]):r for r in archive}
    scores = {u:telemetry[r["family"],r["input_group"]] for u,r in zip(ids,pairs)}
    assert len(ids) == len(pairs) == len(archive) == 151
    families = defaultdict(set)
    for row in read(key):
        families[row["family"]].add((row["original_uid"],row["history_uid"]))
    targets = set()
    home_away = []
    for values in families.values():
        (home, away), = [(a,b) for a,b in values if a!=b]
        assert values == {(home,home),(home,away)} and cards[home]["task"] == cards[away]["task"]
        assert scores[home]["stratum"] == "contains_C" and scores[away]["stratum"] == "all_A"
        targets.update((home,away))
        home_away.append((home,away))
    assert len(targets)==48
    assert all(multiplicity[scores[u]["task"], scores[u]["task_history"]] == 1 for u in targets)
    index = {sha([cards[u]["task"],cards[u]["sources"]]):u for u in targets}
    actual = {}
    def traced(task,sources,request):
        uid = index.get(sha([task,sources]))
        def traced_call(stage,wire):
            if uid is not None and stage == "Writer":
                body=wire["messages"][1]["content"]
                if wire["messages"][0]["content"] == "You are a helpful assistant":
                    visible = json.loads(body.split("<Personas>\n")[1].split("\n<Question>")[0])
                    contract = "native"
                else:
                    visible = json.loads(body)["history"]
                    contract = "compact"
                actual[uid] = (contract + ("_open" if visible else "_empty"),sha(wire))
            return request(stage,wire)
        return generate(task,sources,traced_call)
    measure(generator=traced)
    assert set(actual)==targets
    keep={}
    for name in ("qamc_p_fixed_writer_history_v1","qamc_p_fixed_writer_history_v1_independent"):
        for path in (ROOT/name).glob("Writer*/visible/*/record.json"):
            r=read(path)
            if r["unit"]["method"]=="KEEP" and r["status"]=="OK":
                keep[r["unit"]["root_id"]]=r["request_sha256"]
    assert all(actual[h][1]==keep[h] for h,_ in home_away)
    methods=("anchor","empty","rp","memadapter")
    totals = {}
    for method in methods:
        roles = {}
        for index_side,side in enumerate(("drive","ignore")):
            rs=[scores[p[index_side]] for p in home_away]
            rs=[r for r in rs if all(None not in r["scores"][m] for m in methods)]
            roles[side]={"common_tasks":len(rs),"positions":sum(r["positions"] for r in rs),
                         "match":[sum(r["scores"][method][i] for r in rs) for i in range(2)]}
        totals[method]=roles
    return dict(families=len(home_away),home_KEEP_wire_matches=len(home_away),
                deployed_paths={side:dict(Counter(actual[p[i]][0] for p in home_away)) for i,side in enumerate(("drive","ignore"))},
                four_method_common_Qwen_Detailed_Figure14=totals)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2,sort_keys=True))
