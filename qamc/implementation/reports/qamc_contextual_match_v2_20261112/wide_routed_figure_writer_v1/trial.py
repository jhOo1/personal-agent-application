"""Run the frozen Figure-derived writer on the existing B2 development evidence."""
import argparse
import json
from pathlib import Path
from runpy import run_path

from wide_development import ARMS as CONTROLS, CROSS, PRIVATE, READ, ROOT, RUN as WIDE
from wide_development import compact_wire, ext, sha, validate_online

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
FIG = "G_FIGURE"
PILOT = ROOT / "routed_native_actor_v1/private"


def allocation(parent):
    waves = {w: [u for u in ids if parent["cards"][u]["domain"] == "RPEval"]
             for w, ids in parent["waves"].items() if w.startswith("development")}
    ids = [u for group in waves.values() for u in group]
    if len(set(ids)) != len(ids) or len(ids) != 151 or any(
            parent["cards"][u]["partition"] != "development" for u in ids):
        raise ValueError("Wrong development roster")
    return {"parent": sha(parent), "service": parent["service"], "waves": waves,
            "system": sha(CROSS["FIGURE"]), "files": {f: sha((HERE/f).read_bytes())
                for f in ("trial.py", "PROTOCOL.md", "run.sh")}}


def execute(parent, freeze, wave):
    if parent["service"] != ext.PROBE.read_reference()[1]:
        raise ValueError("Provider identity changed")
    path = RUN/wave
    dest = path/"private"
    if (dest/"SETTLED.json").exists():
        return
    prior = READ(WIDE/wave/"private/SETTLED.json")
    ids = freeze["waves"][wave]
    cards = {u: parent["cards"][u] for u in ids}
    controls = {(r["uid"], r["method"]): r for r in prior["rows"] if r["uid"] in cards}
    if controls.keys() != {(u,a) for u in ids for a in CONTROLS}:
        raise ValueError("Missing control assignment")
    pilot = READ(PILOT/"FROZEN.json")
    if pilot["service"] != freeze["service"]:
        raise ValueError("Pilot service mismatch")
    saved = {r["uid"]: r for r in READ(PILOT/"SETTLED.json")["rows"] if r["method"] == FIG}
    manifest = WIDE/wave/"private/WideActor_MANIFEST.json"
    wires = {sha(v["request"]): v["request"] for v in READ(manifest)["units"]} if manifest.exists() else {}
    jobs, targets = {}, []
    for uid,c in cards.items():
        full, short = (controls[uid,a]["actor_request_sha256"] for a in CONTROLS)
        if uid in saved:
            old = pilot["cards"][uid]
            if old["general_wire_sha256"] != full or sha(old["jobs"]["G_SHORT"]) != short:
                raise ValueError("Pilot evidence changed")
            derived = old["jobs"][FIG]
            if sha(derived) != saved[uid]["actor_request_sha256"]:
                raise ValueError("Pilot candidate mismatched")
            targets.append(saved[uid])
            continue
        wire = wires.get(full) or wires[short]
        common = CROSS["with_system"](wire, ext.BASE["ACTOR"])
        if sha(common) != full or sha(compact_wire(common)) != short:
            raise ValueError("Baseline input differs")
        request = CROSS["with_system"](common, CROSS["FIGURE"])
        if request["messages"][1] != common["messages"][1]:
            raise ValueError("User message differs")
        validate_online(c, request)
        jobs[uid, FIG] = request
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    plan = {"service":freeze["service"], "wave":wave, "parent":sha(freeze), "baseline":sha(prior),
            "jobs":{u:sha(v) for (u,_),v in jobs.items()},
            "limits":{a:len(jobs) for a in ("DerivedWriter","DetailedJudge","Figure14Judge")}}
    ext.PROBE.freeze(dest/"PLAN.json", plan)
    dispatch = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=path, PRIVATE=dest)
    runner = dispatch(plan)
    fresh = []
    for (uid,a), reply in runner.stage("DerivedWriter", jobs, score=True).items():
        wire = jobs[uid,a]
        packet = json.loads(wire["messages"][1]["content"])
        fresh.append(ext.SHARED["make_target"](cards[uid],a,reply,wire,packet,a))
    ext.score_rpe(fresh,cards,runner)
    rows = targets + fresh
    if len(rows) != len(ids) or {r["uid"] for r in rows} != set(ids):
        raise ValueError("Missing derived assignment")
    ext.PROBE.freeze(dest/"SETTLED.json", {"rows":rows, "ledger":runner.ledger, "dispatch":runner.stats})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run"))
    p.add_argument("wave",nargs="?")
    args = p.parse_args()
    parent = READ(PRIVATE/"FROZEN.json")
    f = allocation(parent)
    (RUN/"private").mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if args.action == "freeze":
            ext.PROBE.freeze(RUN/"private/FROZEN.json", f)
        elif f != READ(RUN/"private/FROZEN.json") or args.wave not in f["waves"]:
            raise ValueError("Unknown wave or changed configuration")
        else:
            execute(parent,f,args.wave)
    print(json.dumps({"action":args.action,"wave":args.wave,"allocation":sha(f)}))


if __name__ == "__main__":
    main()
