"""Remove only uses from each registered nonempty development writer packet."""
import json
from collections import Counter, defaultdict
import fixed_writer_trial as t


def main():
    jobs = {}
    for uid, pair in sorted(t.wires.items()):
        wire = pair["KEEP"]
        system, user = wire["messages"]
        packet = json.loads(user["content"])
        assert json.dumps(packet, ensure_ascii=False) == user["content"]
        assert set(packet) == {"task", "task_expert", "history", "uses"} and packet["history"]
        del packet["uses"]
        jobs[uid, "RAW"] = dict(wire, messages=[system, dict(user, content=json.dumps(packet, ensure_ascii=False))])
    assert len(jobs) == len({t.sha(w) for w in jobs.values()}) == 58
    run = t.ROOT / "qamc_p_source_only_58_v1"
    private = run / "private"
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    old = t.read(t.ROOT / "qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")["grades"]
    cards = t.read(t.ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    pin = dict(service=t.pin["service"], parent=t.registration["paired_request_digest"],
               protocol=t.sha((t.HERE/"SOURCE_ONLY_PROTOCOL.md").read_text()),
               requests=t.sha([[u,t.sha(w)] for (u,_),w in jobs.items()]),
               limits={s:58 for s in ("Writer",*t.TRACKS)})
    with t.probe.runner_lock(run/"runner.lock"):
        t.probe.freeze(private/"FROZEN.json", pin)
        engine = t.run_path(str(t.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        engine.__init__.__globals__.update(RUN=run, PRIVATE=private)
        dispatch = engine(pin)
        drafts = dispatch.stage("Writer", jobs)
        out = {}
        for track in t.TRACKS:
            requests = {k:dict(t.CORE.judge_wire_for(t.frames[k[0]][track],r["answer"]),model="qwen3.8-flash")
                        for k,r in drafts.items() if r["status"]=="OK"}
            replies = dispatch.stage(track,requests)
            strata = defaultdict(Counter)
            for uid, arm in jobs:
                n = t.archive["cards"][uid]["positions"]
                g = t.CROSS["score"](replies[uid,arm],n,track) if (uid,arm) in replies else {}
                def matched(score):
                    if score.get("status")=="OK":
                        return (score.get("match",{}) if track=="DetailedJudge" else score).get("matched")
                raw = matched(g)
                for comparator in ("KEEP","EMPTY"):
                    peer = matched(old[track].get(uid,{}).get(comparator,{}))
                    for group in ("all",cards[uid]["stratum"]):
                        row = strata[group,comparator]
                        row["allocated"] += 1
                        if raw is None or peer is None:
                            row["missing"] += 1
                        else:
                            row.update(tasks=1,positions=n,raw=raw,baseline=peer,
                                       wins=int(raw>peer),losses=int(raw<peer),ties=int(raw==peer))
            out[track] = {group+"/"+comp:dict(row) for (group,comp),row in strata.items()}
        receipts=[t.read(p) for p in run.glob("*/visible/*/record.json")]
        report=dict(comparisons=out, statuses=dict(Counter(r["status"] for r in receipts)),
                    dispatch=dispatch.stats,tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                    missing_usage=sum(r.get("usage") is None for r in receipts))
        t.probe.freeze(private/"SETTLED.json",report)
        print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
