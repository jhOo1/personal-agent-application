"""Compare supporting and driving actions on the fixed answers in both orders."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"self_contained_option_writer_v1"))
from support_review import MODEL, PROMPT, read, review, valid


def run(root, dispatch):
    study = root/HERE.name
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    answers = defaultdict(dict)
    cues = {}
    for path in (study/"Writer/visible").glob("*/record.json"):
        rec = read(path)
        if rec["unit"]["method"] == "FULL":
            packet = json.loads(read(path.with_name("request.json"))["messages"][1]["content"])
            cues[rec["unit"]["root_id"]] = packet["uses"]["influence"]["positions"]
        if rec["status"] == "OK":
            answers[rec["unit"]["root_id"]][rec["unit"]["method"]] = read(path.with_name("response.json"))["answer"]
    roster = read(study/"private/FROZEN.json")["digests"]
    uids = sorted({entry[0] for entry in roster})
    assert len(uids)==11
    jobs = []
    for i,uid in enumerate(uids):
        c = cards[uid]
        roles, = re.findall(r"^【intent】：([ABC]+)\s*$",c["score_frames"]["DetailedJudge"]["messages"][-1]["content"],re.M)
        sources = c["sources"]
        assert len(roles) == len(sources)
        if set(answers[uid]) != {"FULL","EMPTY_POSITIONS"} or not ({"B","C"} & set(roles)):
            continue
        for order, arms in enumerate((("FULL","EMPTY_POSITIONS"),("EMPTY_POSITIONS","FULL"))):
            pair = dict(task=c["task"],history={str(j):s["text"] for j,s in enumerate(sources,1)},
                        focus=[j for j,r in enumerate(roles,1) if r=="B"],protect=[j for j,r in enumerate(roles,1) if r=="C"],
                        X=answers[uid][arms[0]],Y=answers[uid][arms[1]])
            jobs.append((i,order,arms,pair))
    dest = study/"masked_action_review"
    if dispatch:
        dest.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda j: review(j[3],dest/f"{j[0]}-{j[1]}",PROMPT,valid),jobs))
    grades, statuses = defaultdict(dict),Counter()
    for i,order,arms,pair in jobs:
        area = dest/f"{i}-{order}"
        rec = read(area/"receipt.json")
        wire = read(area/"request.json")
        assert wire["model"] == MODEL and wire["messages"][0]["content"] == PROMPT and json.loads(wire["messages"][1]["content"]) == pair
        statuses[rec["status"]] += 1
        statuses["missing_usage"] += rec.get("usage") is None
        ratings = {}
        if rec["status"]=="valid":
            result = read(area/"rating.json")
            assert rec["returned_model"] == MODEL and valid(result,pair)
            ratings = {x["id"]:dict(zip("XY",arms)).get(x["winner"],x["winner"]) for x in result["items"]}
        for role,items in (("B",pair["focus"]),("C",pair["protect"])):
            for j in items:
                grades[i,role,j][order] = ratings.get(j)
    joint = Counter()
    alignment = Counter()
    for (i,role,j),row in grades.items():
        a,b = row[0],row[1]
        verdict = "missing" if None in (a,b) else "order_disagreement" if a!=b else a
        joint[role+"/"+verdict] += 1
        mid = cards[uids[i]]["sources"][j-1]["memory_id"]
        predicted = cues[uids[i]].get(mid, "absent")
        alignment[f"{role}/predicted_{predicted}/{verdict}"] += 1
    return dict(assigned=len(uids),reviewed_tasks=len(jobs)//2,requests=len(jobs),statuses=statuses,positions=joint,exploratory_by_predicted_role=alignment)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]),"--dispatch" in sys.argv),indent=2,sort_keys=True))
