"""Test fixed donor answers against unsuccessful applicable histories."""
from collections import Counter, defaultdict
from itertools import permutations
import json
from pathlib import Path
from runpy import run_path
import re
import sys

from wide_inventory import CORE, CROSS, RANK
from qamc.common import sha
from qamc.transport_helpers import read_reference


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    base = Path("reports/qamc_contextual_match_v2_20261112")
    root = repo / "runs" / base.name
    dest = root / "applicable_failure_transfer_v1"
    pin = read(root/"b2_direct_packet_v1/private/FROZEN.json")
    cards = pin["cards"]
    service = read_reference()[1]
    assert service == pin["service"]
    tracks = ("DetailedJudge", "Figure14Judge")
    grades = root/"qamc_p_fixed_writer_qwen_grading_v1"
    own = read(grades/"private/SETTLED.json")["grades"]
    answers = {}
    families = defaultdict(list)
    for p in sorted(root.glob("qamc_p_fixed_writer_history_v1*/Writer*/visible/*/record.json")):
        rec = read(p)
        uid = rec["unit"]["root_id"]
        if rec["status"] != "OK" or rec["unit"]["method"] != "KEEP":
            continue
        assert uid not in answers and rec["reference_config_sha256"] == service
        card = cards[uid]
        roles = re.search(r"【intent】[：:]\s*([ABC]+)", card["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
        if not set(roles).intersection("BC"):
            continue
        answers[uid] = read(p.with_name("response.json"))["answer"]
        families[sha(card["task"])].append(uid)

    def wire(track, target, donor):
        return dict(CORE.judge_wire_for(cards[target]["score_frames"][track], answers[donor]), model="qwen3.8-flash")

    def matched(uid, arm, track):
        cell = own[track].get(uid, {}).get(arm, {})
        m = cell.get("match", cell)
        if cell.get("status") == "OK" and m.get("positions") == cards[uid]["positions"]:
            return m["matched"]
        return None

    jobs = {t:{} for t in tracks}
    pairs = []
    row_index = {}
    for family, uids in sorted(families.items()):
        for target, donor in permutations(sorted(uids), 2):
            n = cards[target]["positions"]
            if cards[target]["sources"] == cards[donor]["sources"]:
                continue
            assert cards[target]["task"] == cards[donor]["task"]
            home = [matched(target,"KEEP",t) for t in tracks]
            if None in home or home == [n,n]:
                continue
            if not all(matched(donor,"KEEP",t) == cards[donor]["positions"] for t in tracks):
                continue
            key = (target, "from_"+sha(donor)[:16])
            entry = dict(family=family[:12], target=sha(target)[:12], donor=sha(donor)[:12],
                         positions=n, home=home, empty=[matched(target,"EMPTY",t) for t in tracks],
                         identical_frames=[], scores={})
            pairs.append(entry)
            for t in tracks:
                for u in (target,donor):
                    p, = [p for p in grades.glob(t+"*/visible/*/record.json")
                          if (read(p)["unit"]["root_id"],read(p)["unit"]["method"]) == (u,"KEEP")]
                    assert read(p.with_name("request.json")) == wire(t,u,u)
                jobs[t][key] = wire(t,target,donor)
                entry["identical_frames"].append(jobs[t][key] == wire(t,donor,donor))
                row_index[t,key] = entry
    assert pairs and len(jobs[tracks[0]])==len(pairs)
    spec = dict(service=service, limits={t:len(jobs[t]) for t in tracks}, requests={t:sorted(sha(v) for v in jobs[t].values()) for t in tracks})
    private = dest/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",spec)
        if (private/"SETTLED.json").exists():
            return read(private/"SETTLED.json")
        cls=run_path(str(repo/base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=cls(spec)
        for t in tracks:
            for key, reply in dispatch.stage(t,jobs[t],score=True).items():
                entry=row_index[t,key]
                grade=CROSS["score"](reply,entry["positions"],t)
                entry["scores"][t]=grade.get("match",grade).get("matched") if grade["status"]=="OK" else None
        meta=[read(p) for p in dest.glob("*/visible/*/record.json")]
        out=dict(applicable_deliveries=len(answers), task_family_sizes=dict(Counter(map(len,families.values()))), pairs=pairs, dispatch=dispatch.stats, statuses=dict(Counter(m["status"] for m in meta)), tokens=sum((m.get("usage") or {}).get("total_tokens",0) for m in meta), unknown_usage=sum(not m.get("usage") for m in meta))
        probe.freeze(private/"SETTLED.json",out)
        return out

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2))
