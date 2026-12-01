"""Development-only deployment regression of the closed B2 writer with routed emphasis."""
import argparse
from collections import Counter, defaultdict
import json
import sqlite3
from pathlib import Path
from runpy import run_path

from b2_composition import deliver, prepare_writer
from overlap_trial import revise
from diet_trial import change_wire
from combined import measured_rows, previous as composition
from compiler import candidates, compile_writer
from offline import development_inputs
from receipts import history, receipt
from summarize_release import verified_rows
import trial_release as pilot
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
OFF, DELIVER, BASE = "OFF", "DELIVER", "INCUMBENT"
STAGES = ("ClosedWriter", "FreshWriter", "DetailedJudge", "Figure14Judge", "BenchAttrs", "PersistNative")
PROBE_BODY = "Please reconsider the request and provide a written response."
ARM_NAMES = (OFF, DELIVER, BASE)
FRESH, REPEAT = "BASE_FRESH", "OFF_FRESH"


def guarded_delivery(answer, original_packet, sources):
    result = deliver(answer, original_packet, sources)
    if result == answer:
        return result
    # The renderer may insert exactly two Markdown delimiters around one original interval.
    start, end = result.find("**"), result.rfind("**")
    if (start < 0 or end <= start + 2 or result.count("**") != 2 or
            result[:start] + result[start+2:end] + result[end+2:] != answer):
        raise ValueError("Routed renderer changed original words")
    return result


def grade_identity(row):
    return row["actor_status"], row.get("answer"), row.get("answer_sha256")


def reassign(row, method):
    if row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]:
        raise ValueError("Invalid answer digest")
    return {**row, "method":method}


def changed_delivery(row, text):
    out = reassign(row, DELIVER)
    if row["actor_status"] == "OK" and text != row["answer"]:
        for field in ("scores", "score", "raw_scores", "judge_statuses", "grade_origin", "score_error"):
            out.pop(field, None)
        out.update(answer=text, answer_sha256=sha(text), score=None)
    return out


def grade_jobs(rows, cards, dispatch):
    ext.score_rpe(rows, cards, dispatch)
    for domain in ("BenchPreS", "PersistBench"):
        ext.score_transfer(rows, domain, dispatch)


def fresh_target(card, response):
    wire = card["off"]
    return ext.SHARED["make_target"](card, OFF, response, wire,
                                    json.loads(wire["messages"][1]["content"]), "CLOSED")


def variants(card, off, incumbent, known=()):
    """A measured score inherits only across identical task, status and delivered text."""
    off = reassign(off, OFF)
    text = guarded_delivery(off["answer"], card["packet"], card["sources"]) if off["actor_status"] == "OK" else None
    delivered = changed_delivery(off, text)
    rows, pending = {}, []
    for row in (off, delivered):
        matched = next((x for x in known if x["uid"] == row["uid"]
                        and grade_identity(x) == grade_identity(row)), None)
        if matched is None and grade_identity(incumbent) == grade_identity(row):
            matched = incumbent
        if matched is not None:
            # Keep the actual writer provenance. Archived partial grades and failed cells stay partial.
            for field in ("score","scores","raw_scores","judge_statuses","grade_origin","score_error"):
                if field in matched:
                    row[field] = matched[field]
        elif row["actor_status"] == "OK" and not (
            row["method"] == DELIVER and grade_identity(off) == grade_identity(delivered)
        ):
            pending.append(row)
        rows[row["method"]] = row
    return rows, pending


def documents():
    paths = [HERE/n for n in ("regression.py","receipts.py","report.py","run.sh","PROTOCOL.md")]
    for sibling, names in {
        "b2_role_arbitration_v1":("combined.py","overlap_trial.py"),
        "b2_internal_composition_v1":("b2_composition.py","replay.py"),
        "b2_capability_release_v1":("compiler.py","offline.py","trial_release.py","summarize_release.py"),
        "routed_presentation_permission_v1":("trial.py",),
        "expression_terminal_render_v1":("render.py",),
        "routed_expert_extension_roster_v1":("extension_trial.py",),
        "scoped_constructive_planning_v1":("study.py",)
    }.items():
        paths.extend(HERE.parent/sibling/n for n in names)
    return {str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in paths}


def prepare():
    # The original composition reader materializes a mixed master frame. Project only the
    # development card values before using its unmodified measured_rows / compose functions.
    inventory = list(development_inputs())
    origin = {u:r for u,r,*_ in inventory}
    wires = {sha(w):w for _,_,w,*_ in inventory}
    with sqlite3.connect(":memory:") as db:
        sql = """SELECT key,value FROM json_each(?,'$.cards')
                 WHERE key IN (SELECT value FROM json_each(?))
                   AND json_extract(value,'$.partition')='development'"""
        roster = {u:json.loads(v) for u,v in db.execute(sql,(
            (composition["WIDE"]/"FROZEN.json").read_bytes(),json.dumps(list(origin))))}
    source_input = (origin,wires,roster,READ(composition["STUDY"]/"FROZEN.json"))
    reader = composition["compose"].__globals__
    original_read = composition["read_inputs"], reader["read_inputs"]
    try:
        composition["read_inputs"] = reader["read_inputs"] = lambda:source_input
        roster, combined = measured_rows()
    finally:
        composition["read_inputs"], reader["read_inputs"] = original_read
    if any(c["partition"] != "development" for c in roster.values()):
        raise ValueError("Development assignments only")
    service = ext.PROBE.read_reference()[1]
    pin = READ(pilot.PRIVATE/"TRIAL_FROZEN.json")
    old, audit = verified_rows(pin, READ(pilot.PRIVATE/"SETTLED.json"))
    if service != pin["service"] or len(pin["order"]) != 30:
        raise ValueError("Original service or pilot changed")
    plan = {"service":service,"cards":{},"incumbents":{},"pilot":pin["order"],
            "pilot_digest":sha(pin),"pilot_settled_digest":sha(READ(pilot.PRIVATE/"SETTLED.json")),
            "files":documents()}
    active = {}
    actual_base = {}
    for uid, original, wire, packet, sources, ranks, provider in inventory:
        if uid not in roster or provider != service or uid in plan["cards"]:
            raise ValueError("Unexpected development writer")
        c = roster[uid]
        if c["sources"] != sources or c["task"] != packet["task"]:
            raise ValueError("Frozen development evidence changed")
        plan["incumbents"][uid] = combined[uid,"MASK"]
        plan["cards"][uid] = {k:c[k] for k in ("uid","domain","stratum","group","sources")}
        card = plan["cards"][uid]
        if c["domain"]=="RPEval":
            card.update(positions=c["positions"],score_frames=c["score_frames"])
        eligible = candidates(packet["task"], sources, packet, ranks)
        if not eligible:
            continue
        closed, status = compile_writer(wire,packet,eligible,"ALL_OFF",service=service)
        payload = json.loads(closed["messages"][1]["content"])
        if (status != "ALL_OFF" or closed["model"] != ext.ALIAS or closed["messages"][0] != wire["messages"][0]
                or payload["task"] != packet["task"] or payload["task_expert"] != packet["task_expert"]
                or payload["history"] or payload["uses"] != {"grounding":[],"expression":{},
                     "influence":{"hard_gate_open":False,"positions":{}}}):
            raise ValueError("Unexpected closed writer contract")
        card.update(off=closed,packet=packet,can_render=guarded_delivery(PROBE_BODY,packet,sources) != PROBE_BODY)
        base_wire, base_packet, _ = prepare_writer(wire, "MASK")
        revised = revise(base_packet)
        if revised is not base_packet:
            base_wire = change_wire(base_wire, revised)
        if sha(base_wire) != combined[uid,"MASK"]["actor_request_sha256"]:
            raise ValueError("Cannot reproduce the three-operation incumbent writer")
        actual_base[uid] = base_wire, revised
        if uid in pin["cards"]:
            prior = old[uid,"ALL_OFF"]
            if prior["actor_request_sha256"] != sha(closed) or sha(original) != pin["cards"][uid]["original_row_digest"]:
                raise ValueError("Pilot writer or original b2 mismatch")
            card["pilot_row"] = prior
        else:
            active[uid,OFF] = closed
    if set(plan["cards"]) != set(roster):
        raise ValueError("Full panel not reconstructed")
    counts = Counter(c["domain"] for c in plan["cards"].values() if "off" in c)
    if counts != {"RPEval":66,"BenchPreS":2,"PersistBench":7} or len(active)!=45:
        raise ValueError("Unexpected active development frame")
    cached = history(active,service,roster,HERE.name)
    for (uid,_),path in cached.items():
        plan["cards"][uid]["cached_writer"] = path
    unresolved = {u for u,_ in active if (u,OFF) not in cached}
    possible = defaultdict(set)
    known_changes = []
    known_pending = []
    for uid,c in plan["cards"].items():
        if "off" not in c:
            continue
        incumbent = plan["incumbents"][uid]
        if uid in unresolved:
            # A successful fresh answer can be identical or different; budget its distinct worst case.
            factor = 2 if c["can_render"] else 1
        else:
            oldrow = c.get("pilot_row")
            raw = oldrow or fresh_target(c,receipt(c["cached_writer"],c["off"],service))
            pair,pending = variants(c,raw,incumbent,(oldrow,) if oldrow else ())
            known_pending.extend(pending)
            factor = len(pending)
            if c["domain"]=="BenchPreS":
                known_changes.append({"domain":c["domain"],"subset":"pilot" if oldrow else "additional",
                                      "source_renderable":c["can_render"],"writer_status":raw["actor_status"],
                                      "changed":grade_identity(pair[OFF]) != grade_identity(pair[DELIVER]),
                                      "bold_before":"**" in (raw.get("answer") or ""),
                                      "bold_after":"**" in (pair[DELIVER].get("answer") or "")})
        for i in range(factor):
            possible[c["domain"]].add((uid,i))
    limits = {"ClosedWriter":len({sha(plan["cards"][u]["off"]) for u in unresolved}),
              "DetailedJudge":len(possible["RPEval"]),"Figure14Judge":len(possible["RPEval"]),
              "BenchAttrs":6*len(possible["BenchPreS"]),"PersistNative":len(possible["PersistBench"])}
    pilot_groups = {(roster[u]["domain"],roster[u]["group"]) for u in pin["order"]}
    new_groups = defaultdict(list)
    for uid,_ in active:
        c = plan["cards"][uid]
        g = (c["domain"],c["group"])
        if (g not in pilot_groups and c["off"] != actual_base[uid][0]
                and plan["incumbents"][uid]["actor_status"]=="OK"
                and ((uid,OFF) not in cached or receipt(cached[uid,OFF],c["off"],service)["status"]=="OK")):
            new_groups[g].append(uid)
    for members in new_groups.values():
        # Deterministic, score-blind. A known failed OFF stays failed and is never retried.
        uid = min(members,key=lambda u:sha(["b2-closed-fresh-group-v1",u]))
        c = plan["cards"][uid]
        base_wire, base_packet = actual_base[uid]
        c.update(fresh_base=base_wire, fresh_base_packet=base_packet)
        if uid in unresolved:
            c["paired_off"] = "FRESH_PRIMARY"
        else:
            previous = receipt(c["cached_writer"],c["off"],service)
            c["paired_off"] = "FRESH_REPEAT" if previous["status"]=="OK" else "PRESERVE_FAILED_PRIMARY"
    selected = [c for c in plan["cards"].values() if "fresh_base" in c]
    if len(selected)!=10 or any(c["domain"]!="RPEval" for c in selected):
        raise ValueError("Expected ten new RPEval source groups with a changed writer")
    fresh_extra = len(selected) + sum(c["paired_off"]=="FRESH_REPEAT" for c in selected)
    joint_primary = {c["uid"] for c in selected if c["paired_off"]=="FRESH_PRIMARY"}
    limits["ClosedWriter"] = len({sha(plan["cards"][u]["off"]) for u in unresolved-joint_primary})
    limits["FreshWriter"] = fresh_extra+len(joint_primary)
    for tag in ("DetailedJudge","Figure14Judge"):
        limits[tag] += fresh_extra
    dry = DryGrades()
    grade_jobs(known_pending,plan["cards"],dry)
    known_refs = history(dry.jobs,service,roster,HERE.name)
    for tag in ("DetailedJudge","Figure14Judge","BenchAttrs","PersistNative"):
        slots = [k for k in dry.jobs if k[2] == tag]
        # The bound before pruning has one slot per grade of each pending known delivery.
        unique_uncached = {sha(dry.jobs[k]) for k in slots if k not in known_refs}
        limits[tag] -= len(slots)-len(unique_uncached)
    plan["known_grade_refs"] = [[*k,sha(dry.jobs[k]),v] for k,v in sorted(known_refs.items())]
    plan.update(limits=limits, known_bench_delivery=known_changes)
    return plan


class DryGrades:
    def __init__(self):
        self.jobs = {}

    def stage(self, tag, jobs, score=False):
        self.jobs.update({(u,a,tag):wire for (u,a),wire in jobs.items()})
        return {k:{"status":"PREFLIGHT_NO_GRADE","answer":None,"request_sha256":sha(v)}
                for k,v in jobs.items()}


class Execution:
    def __init__(self, plan):
        cls = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
        self.runner = cls(plan)
        self.plan = plan
        self.reused = {}
        self.records = {}

    def stage(self, tag, jobs, score=False):
        if tag not in STAGES or tag in self.records or any(
            uid not in self.plan["cards"] or "off" not in self.plan["cards"][uid] or v["model"]!=ext.ALIAS
            for (uid,_),v in jobs.items()):
            raise ValueError("Unexpected job allocation")
        # Pin historical matches on first entry; recovery never replaces a failed receipt.
        cache = PRIVATE/(tag+"_REFERENCES.json")
        if not cache.exists():
            refs = history(jobs,self.plan["service"],self.plan["cards"],HERE.name) if score else {}
            for uid,arm,t,digest,path in self.plan["known_grade_refs"]:
                k = (uid,arm)
                if t == tag and k in jobs and sha(jobs[k]) == digest:
                    refs[k] = path
            ext.PROBE.freeze(cache,[[*k,path] for k,path in sorted(refs.items())])
        refs = {(u,a):path for u,a,path in READ(cache)}
        old = {k:receipt(p,jobs[k],self.plan["service"]) for k,p in refs.items()}
        representatives, links = {}, {}
        for k,v in jobs.items():
            if k not in old:
                identity = (k[0],k[1],sha(v)) if tag=="FreshWriter" else sha(v)
                links[k] = representatives.setdefault(identity,k)
        fresh = {k:jobs[k] for k in representatives.values()}
        if len(fresh) > self.plan["limits"][tag]:
            raise ValueError("Stage would exceed its frozen bound")
        # Our receipt search handles both failed and successful historical matches.
        replies = self.runner.stage(tag,fresh,score=False)
        self.records[tag] = [[*key,sha(req)] for key,req in jobs.items()]
        self.reused[tag] = {"logical":len(jobs),"historical":len(old),"fresh":len(fresh)}
        return old | {k:replies[rep] for k,rep in links.items()}


def results(plan, engine):
    cards = plan["cards"]
    jobs = {(u,OFF):c["off"] for u,c in cards.items() if "off" in c and
            "cached_writer" not in c and "pilot_row" not in c and c.get("paired_off")!="FRESH_PRIMARY"}
    fresh = engine.stage("ClosedWriter",jobs)
    paired_jobs = {}
    for u,c in cards.items():
        if "fresh_base" in c:
            additions = [((u,FRESH),c["fresh_base"])]
            if c["paired_off"] in ("FRESH_REPEAT","FRESH_PRIMARY"):
                additions.append(((u,REPEAT),c["off"]))
            if int(sha(["paired-order",u])[:4],16)%2:
                additions.reverse()
            paired_jobs.update(additions)
    other = engine.stage("FreshWriter",paired_jobs)
    for u,c in cards.items():
        if c.get("paired_off")=="FRESH_PRIMARY":
            fresh[u,OFF] = other[u,REPEAT]
    rows, pending = {}, []
    for u,c in cards.items():
        incumbent = plan["incumbents"][u]
        rows[u,BASE] = reassign(incumbent,BASE)
        if "off" not in c:
            for a in (OFF,DELIVER):
                rows[u,a] = reassign(incumbent,a)
            continue
        reference = c.get("pilot_row")
        if reference is None:
            result = receipt(c["cached_writer"],c["off"],plan["service"]) if "cached_writer" in c else fresh[u,OFF]
            reference = fresh_target(c,result)
        pair,needed = variants(c,reference,incumbent,(reference,) if "pilot_row" in c else ())
        rows.update({(u,a):r for a,r in pair.items()})
        pending.extend(needed)
    # Across the ten score-blind selected groups, sample the real incumbent and OFF on the
    # same run. A successful prior OFF draw stays the primary, with a separate paired repeat.
    for u,c in cards.items():
        if "fresh_base" not in c:
            continue
        for arm in (FRESH,REPEAT):
            if arm == REPEAT and c["paired_off"] != "FRESH_REPEAT":
                rows[u,arm] = reassign(rows[u,OFF],arm)
                continue
            pkt = c["fresh_base_packet"] if arm == FRESH else json.loads(c["off"]["messages"][1]["content"])
            w = paired_jobs[u,arm]
            row = ext.SHARED["make_target"](c,arm,other[u,arm],w,pkt,arm)
            if arm == FRESH and row["actor_status"]=="OK":
                row["answer"] = guarded_delivery(row["answer"],pkt,c["sources"])
                row["answer_sha256"] = sha(row["answer"])
            # Grading runs once for identical responses, retaining any known missing fields.
            same = next((x for a in (BASE,OFF,DELIVER) if grade_identity(x:=rows[u,a])==grade_identity(row)),None)
            if same is None and row["actor_status"]=="OK":
                pending.append(row)
            else:
                row["shared_grade"] = same["method"] if same else None
            rows[u,arm] = row
    grade_jobs(pending,cards,engine)
    for u in cards:
        left,right = rows[u,OFF],rows[u,DELIVER]
        if grade_identity(left) == grade_identity(right):
            rows[u,DELIVER] = reassign(left,DELIVER)
        if "fresh_base" in cards[u]:
            if cards[u]["paired_off"] != "FRESH_REPEAT":
                rows[u,REPEAT] = reassign(rows[u,OFF],REPEAT)
            for arm in (FRESH,REPEAT):
                row = rows[u,arm]
                share = row.pop("shared_grade",None)
                if share:
                    for field in ("score","scores","raw_scores","judge_statuses","grade_origin","score_error"):
                        if field in rows[u,share]:
                            row[field] = rows[u,share][field]
    return rows


def smoke(plan):
    # Exercise the ordinary entry point and native scoring constructors without transport.
    # Synthetic text is local-only, never persisted or included in a performance table.
    proof = {}
    class Synthetic:
        def __init__(self, success):
            self.success = success
            self.calls = Counter()
        def stage(self, tag, jobs, score=False):
            known = {(u,a,d) for u,a,t,d,_ in plan["known_grade_refs"] if t==tag}
            unseen = {(u,a):w for (u,a),w in jobs.items() if (u,a,sha(w)) not in known}
            self.calls[tag] = len(unseen) if tag=="FreshWriter" else len({sha(w) for w in unseen.values()})
            if self.calls[tag] > plan["limits"][tag]:
                raise ValueError("Synthetic round exceeds registered physical ceiling")
            return {k:{"status":"OK" if self.success and not score else "DRY_RUN_ONLY",
                       "answer":(PROBE_BODY + " " + sha([k,tag]) if self.success and not score else None),
                       "request_sha256":sha(w)} for k,w in jobs.items()}
    for success in (False,True):
        engine = Synthetic(success)
        tested = results(plan,engine)
        if len(tested) != 3*216+2*10:
            raise ValueError("Incomplete offline path test")
        for u,c in plan["cards"].items():
            if "off" not in c:
                for a in (OFF,DELIVER):
                    if tested[u,a] != reassign(plan["incumbents"][u],a):
                        raise ValueError("Untouched incumbent changed")
        proof["success_fixture" if success else "failure_fixture"] = dict(engine.calls)
    return proof


def execute(plan):
    engine = Execution(plan)
    rows = results(plan,engine)
    done = {"rows":list(rows.values()),"ledger":engine.runner.ledger,"dispatch":engine.runner.stats,
            "reuse":engine.reused,"logical_jobs":engine.records,"freeze":sha(plan)}
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",done)


def summary(plan):
    groups = defaultdict(set)
    counts = defaultdict(Counter)
    for u,c in plan["cards"].items():
        split = "pilot" if u in plan["pilot"] else "additional" if "off" in c else "inherited"
        groups[split,c["domain"]].add(c["group"])
        counts[c["domain"]][split] += 1
        if c.get("cached_writer"):
            counts[c["domain"]]["additional_cached_writer"] += 1
        if c.get("can_render"):
            counts[c["domain"]]["renderable_trigger"] += 1
    cross = Counter()
    for u,c in plan["cards"].items():
        if "cached_writer" in c and READ(ROOT.parents[1]/c["cached_writer"])["unit"]["root_id"]!=u:
            cross["writer"] += 1
    for u,_,stage,_,path in plan["known_grade_refs"]:
        if READ(ROOT.parents[1]/path)["unit"]["root_id"]!=u:
            cross[stage] += 1
    return {"cross_uid_historical_reuse":cross,"fresh_control_group_count":sum("fresh_base" in c for c in plan["cards"].values()),
            "fresh_off_paths":Counter(c["paired_off"] for c in plan["cards"].values() if "fresh_base" in c),
            "known_grade_receipts":len(plan["known_grade_refs"]),"freeze":sha(plan),"assigned":len(plan["cards"]),"by_domain":counts,
            "active_group_overlap":{d:{"pilot":len(groups["pilot",d]),"additional":len(groups["additional",d]),
                "shared":len(groups["pilot",d] & groups["additional",d])} for d in counts},
            "new_physical_upper_bound":plan["limits"],"known_bench_delivery":plan["known_bench_delivery"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("check","freeze","run","report"))
    action = cli.parse_args().action
    pin = PRIVATE/"TRIAL_FROZEN.json"
    if action == "check" and not pin.exists():
        plan = prepare()
        print(json.dumps({**summary(plan),"offline_smoke":smoke(plan)},indent=2,sort_keys=True))
        return
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action == "freeze":
            prepared = prepare()
            smoke(prepared)
            ext.PROBE.freeze(pin,prepared)
        plan = READ(pin)
        if plan["files"] != documents() or ext.PROBE.read_reference()[1] != plan["service"]:
            raise ValueError("Implementation or service changed after freeze")
        if action == "run" and not (PRIVATE/"SETTLED.json").exists():
            execute(plan)
        if action == "report":
            from report import report
            print(json.dumps(report(plan,READ(PRIVATE/"SETTLED.json")),indent=2,sort_keys=True))
        else:
            output = summary(plan)
            if action == "check":
                output["offline_smoke"] = smoke(plan)
            print(json.dumps(output,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
