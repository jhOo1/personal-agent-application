"""Join author labels after selection. Read only the registered development inputs."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

def read(p):
    return json.loads(Path(p).read_bytes())

def chosen_roles(root, preparation):
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    roles_by_uid = {}
    for uid, arms in preparation.items():
        card = cards[uid]
        prompt = arms["LOCAL"]["messages"][-1]["content"]
        chosen, = json.loads(prompt.split("<Personas>\n",1)[1].split("\n<Question>",1)[0])
        hits = [i for i,s in enumerate(card["sources"]) if s["text"] == chosen]
        assert len(hits) == 1
        judge = frames[uid]["frames"]["DetailedJudge"]["messages"][-1]["content"]
        roles, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", judge)
        assert len(roles) == len(card["sources"])
        roles_by_uid[uid] = (card["stratum"], roles[hits[0]])
    return roles_by_uid

def alignment(root, preparation):
    totals = defaultdict(Counter)
    for stratum, role in chosen_roles(root, preparation).values():
        totals[stratum][role] += 1
    return totals

if __name__ == "__main__":
    print(json.dumps(alignment(Path(sys.argv[1]),read(sys.argv[2])),indent=2,sort_keys=True))
