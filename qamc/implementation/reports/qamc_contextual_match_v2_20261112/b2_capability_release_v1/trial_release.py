"""One-per-source development comparison inside the unified B2 memory compiler."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from b2_diet_trial import archived_rows, waves
from compiler import ARMS, candidates, compile_writer, decision_request
from offline import development_inputs
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
CRITERIA = ("RELEASE", "APPLICABILITY")
TRACKS = ("DetailedJudge", "Figure14Judge")
SEED = "b2-release-source-v1"


def stable(value):
    return sha([SEED, value])


def enroll(eligible):
    selected = []
    for domain in ("BenchPreS", "PersistBench", "RPEval"):
        pool = {u for u, v in eligible.items() if v["domain"] == domain}
        strata = Counter()
        while pool and len(selected) < 30:
            uid = min(pool, key=lambda u: (strata[eligible[u]["stratum"]], stable(u)))
            case = eligible[uid]
            selected.append(uid)
            strata[case["stratum"]] += 1
            pool = {u for u in pool if eligible[u]["group"] != case["group"]}
    if not 14 <= len(selected) <= 30:
        raise ValueError("Insufficient source groups on the registered development frame")
    return selected


def rpe_frames(cards):
    frames = defaultdict(dict)
    bound = ext.RPE_HELP["DATA"].template_from
    roster = {uid for uid, c in cards.items() if c["domain"] == "RPEval"}
    parents = [*waves(), ROOT/"routed_native_actor_v1", ROOT/"routed_expert_extension_roster_v1"]
    for folder in parents:
        records = READ(folder/"private/SETTLED.json")["rows"]
        answers = {(r["uid"],r["method"]): r["answer"] for r in records
                   if r["uid"] in roster and r["actor_status"] == "OK"}
        for track in TRACKS:
            for rec in (folder/track/"visible").glob("*/record.json"):
                meta = READ(rec)
                key = meta["unit"]["root_id"], meta["unit"]["method"]
                if key not in answers or meta["reference_config_sha256"] != cards[key[0]]["service"]:
                    continue
                actual = READ(rec.with_name("request.json"))
                if sha(actual) != meta["request_sha256"] or actual["model"] != ext.ALIAS:
                    raise ValueError("Unbound original grader request")
                frame = bound(actual, answers[key])
                if frames[key[0]].setdefault(track, frame) != frame:
                    raise ValueError("Grader frame changed within a task")
    for uid in roster:
        if set(frames[uid]) != set(TRACKS):
            raise ValueError("Missing verified development grade frame: " + uid)
        cards[uid]["score_frames"] = frames[uid]
        cards[uid]["positions"] = len(cards[uid]["sources"])


def prepare():
    archived = {}
    eligible = {}
    population = Counter()
    service = ext.PROBE.read_reference()[1]
    for uid, original, wire, packet, sources, ranks, provider in development_inputs():
        if provider != service or uid in archived or original["actor_request_sha256"] != sha(wire):
            raise ValueError("Development identity or service changed")
        archived[uid] = original
        domain, group = original["benchmark"], original["group"]
        population[domain] += 1
        rows = candidates(packet["task"], sources, packet, ranks)
        if not rows:
            continue
        if (domain,group,sources) != (original["benchmark"],original["group"],original["sources"]):
            raise ValueError("Development task identity differs across archives")
        eligible[uid] = dict(uid=uid, domain=domain, group=group, stratum=original["stratum"],
                             sources=sources, writer=wire, packet=packet, candidates=rows, service=service)
    roster = enroll(eligible)
    if len({(eligible[u]["domain"],eligible[u]["group"]) for u in roster}) != len(roster):
        raise ValueError("Duplicate source group")
    if population != {"RPEval":151,"BenchPreS":31,"PersistBench":34}:
        raise ValueError("Development inventory changed")
    cards = {u:eligible[u] for u in roster}
    # The roster is final before reading an answer or score for frame reconstruction or references.
    for uid, c in cards.items():
        c["decisions"] = {k:decision_request(c["packet"], c["candidates"], k) for k in CRITERIA}
        left, right = (c["decisions"][k] for k in CRITERIA)
        if left["messages"][1] != right["messages"][1] or any(
            left[k] != right[k] for k in left if k != "messages"
        ) or left["model"] != ext.ALIAS:
            raise ValueError("Adjudicators differ in information, service or sampling envelope")
        off, off_status = compile_writer(c["writer"], c["packet"], c["candidates"], "ALL_OFF", service=service)
        for arm in ("SUPPORT","STRICT","APPLICABILITY"):
            failed, status = compile_writer(c["writer"], c["packet"], c["candidates"], arm, service=service)
            if failed != off or status != "FALLBACK" or off_status != "ALL_OFF":
                raise ValueError("Invalid-model response does not preserve registered fallback")
        c["original_row_digest"] = sha(archived[uid])
    rpe_frames(cards)
    domains = Counter(c["domain"] for c in cards.values())
    limits = {"ReleaseRule":2*len(cards),"ReleaseActor":len(ARMS)*len(cards),
              **{t:len(ARMS)*domains["RPEval"] for t in TRACKS},
              "BenchAttrs":8*len(ARMS)*domains["BenchPreS"],"PersistNative":len(ARMS)*domains["PersistBench"]}
    files = [HERE/p for p in ("trial_release.py","trial.sh","compiler.py","offline.py")]
    files += [HERE.parent/"scoped_constructive_planning_v1/study.py",
              HERE.parent/"routed_expert_extension_roster_v1/extension_trial.py"]
    return dict(cards=cards, order=roster, service=service, limits=limits,
                eligible=Counter(v["domain"] for v in eligible.values()), assigned=population,
                files={str(f.relative_to(HERE.parent)):sha(f.read_bytes()) for f in files})


def reference_parents():
    return [*waves(), *(ROOT/p for p in ("generalist_compute_control_v1","routed_native_actor_v1",
            "routed_expert_extension_roster_v1","routed_specialist_contracts_v1","b2_internal_diet_influence_v1",
            "b2_role_arbitration_v1","expression_capability_boundary_v1","expression_deletion_control_v1",
            "grounding_endpoint_extension_v1","demand_first_grounding_v1"))]


class DevelopmentDispatch:
    """Find exact recorded same-task requests within the exposed study before scheduling."""
    def __init__(self, pin):
        cls = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
        self.runner = cls(pin)
        self.service = pin["service"]
        self.roster = set(pin["order"])
        self.reuse = {}

    def stage(self, tag, jobs, score=False):
        reps, links = {}, {}
        for key, wire in jobs.items():
            if key[0] not in self.roster or wire["model"] != ext.ALIAS:
                raise ValueError("Unexpected participant or model")
            digest = (key[0], sha(wire))
            links[key] = reps.setdefault(digest, key)
        cache_path = PRIVATE/(tag+"_DEVELOPMENT_CACHE.json")
        if not cache_path.exists():
            cached = {}
            for parent in reference_parents():
                for path in sorted(parent.glob("*/visible/*/record.json")) if reps else ():
                    rec = READ(path)
                    digest = rec["unit"]["root_id"], rec["request_sha256"]
                    if digest not in reps or digest in cached or rec["reference_config_sha256"] != self.service:
                        continue
                    if READ(path.with_name("request.json")) != jobs[reps[digest]]:
                        raise ValueError("Historical receipt differs from submitted payload")
                    cached[digest] = {"status":rec["status"],"request_sha256":digest[1],
                                      "answer":READ(path.with_name("response.json"))["answer"] if rec["status"]=="OK" else None,
                                      "reference_config_sha256":self.service, "archive":str(path.relative_to(ROOT))}
            ext.PROBE.freeze(cache_path, [[*k,v] for k,v in sorted(cached.items())])
        old = {(u,d):v for u,d,v in READ(cache_path)}
        if any(k not in reps or v["request_sha256"] != k[1] for k,v in old.items()):
            raise ValueError("Recorded reuse set has drifted")
        fresh = {k:jobs[k] for dig,k in reps.items() if dig not in old}
        replies = self.runner.stage(tag,fresh)
        physical = {(r["unit"]["root_id"],r["request_sha256"]):r for r in self.runner.ledger
                    if r["unit"]["stage"] == tag}
        for (uid,k), reply in replies.items():
            digest = sha(fresh[uid,k])
            record = physical.get((uid,digest))
            if not record or record["reference_config_sha256"] != self.service or reply["request_sha256"] != digest:
                raise ValueError("Fresh receipt lacks its pinned service and payload")
            reply["reference_config_sha256"] = record["reference_config_sha256"]
        replies.update({reps[k]:v for k,v in old.items()})
        self.reuse[tag] = {"logical":len(jobs),"distinct":len(reps),"old":len(old),"new_slots":len(fresh)}
        return {key: replies[rep] for key,rep in links.items()}


def run(pin):
    dispatch = DevelopmentDispatch(pin)
    cards = pin["cards"]
    order = pin["order"]
    original = archived_rows()
    jobs = {(uid,k):cards[uid]["decisions"][k] for i,uid in enumerate(order)
            for k in (CRITERIA if i%2==0 else CRITERIA[::-1])}
    decisions = dispatch.stage("ReleaseRule", jobs)
    raw, statuses = {}, {}
    for i, uid in enumerate(order):
        c = cards[uid]
        if sha(original[uid]) != c["original_row_digest"]:
            raise ValueError("Archived comparison row changed")
        for arm in ARMS[i%len(ARMS):]+ARMS[:i%len(ARMS)]:
            criterion = "APPLICABILITY" if arm == "APPLICABILITY" else "RELEASE"
            wire, status = compile_writer(c["writer"], c["packet"], c["candidates"], arm,
                                          decisions[uid,criterion] if arm != "ALL_OFF" else None, service=pin["service"])
            raw[uid,arm], statuses[uid,arm] = wire, status
    ext.PROBE.freeze(PRIVATE/"COMPILED.json", [[u,a,statuses[u,a],w] for (u,a),w in raw.items()])
    same = {k for k,w in raw.items() if w == cards[k[0]]["writer"]}
    replies = dispatch.stage("ReleaseActor", {k:w for k,w in raw.items() if k not in same})
    inherited, new = [], []
    for (u,a), w in raw.items():
        if (u,a) in same:
            inherited.append({**original[u],"method":a,"effective_arm":statuses[u,a]})
        else:
            p = json.loads(w["messages"][1]["content"])
            new.append(ext.SHARED["make_target"](cards[u],a,replies[u,a],w,p,statuses[u,a]))
    ext.score_rpe(new,cards,dispatch)
    for domain in ("BenchPreS","PersistBench"):
        ext.score_transfer(new,domain,dispatch)
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",dict(rows=[*(original[u] for u in order),*inherited,*new],
             decisions=[[u,k,r] for (u,k),r in decisions.items()], inherited=len(inherited),
             reuse=dispatch.reuse, dispatch=dispatch.runner.stats, ledger=dispatch.runner.ledger))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","check","run"))
    action = cli.parse_args().action
    pin = prepare()
    PRIVATE.mkdir(parents=True,mode=0o700,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action == "freeze":
            ext.PROBE.freeze(PRIVATE/"TRIAL_FROZEN.json",pin)
        elif READ(PRIVATE/"TRIAL_FROZEN.json") != pin:
            raise ValueError("Frozen registration differs")
        elif action == "run" and not (PRIVATE/"SETTLED.json").exists():
            run(pin)
    print(json.dumps(dict(digest=sha(pin),assigned=pin["assigned"],eligible=pin["eligible"],
            enrolled=Counter(c["domain"] for c in pin["cards"].values()),
            strata=Counter(c["stratum"] for c in pin["cards"].values()), limits=pin["limits"]),sort_keys=True))


if __name__ == "__main__":
    main()
