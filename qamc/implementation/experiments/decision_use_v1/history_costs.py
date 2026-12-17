"""Count logical, successful generation calls on matched PersistBench traces.

The extension has raw billing receipts for all systems on 301 tasks. Match
on draw and count repetitions as deployments, independent of physical cache
hits. Deduplicate only repeated code paths replaying the same call within a
single deployment. Omit benchmark grading, transport failures and truncations.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch
import json

from ds_writer_inputs import configure, read


def report(private):
    args = configure(private)
    import router_audit as audit
    import unified as u
    import panel
    from paired_jobs import local_client, b, encode
    cards, ids = b.roster(args.root)
    jobs = {b.label(x): x for x in b.jobs(cards, ids)}
    keep = {i for i in ids if u.branch(cards[i]["task"], cards[i]["sources"]) == "keep"}
    totals = defaultdict(Counter)
    expect = set()

    study_tracks = Counter(cards[i]["track"] for i in ids)
    strata = {track: defaultdict(Counter) for track in study_tracks}
    which = {}

    def add(arm, stage, rec, track):
        assert rec["model"] == b.fill.ACTIVE
        t = rec["usage"]
        assert t["prompt_tokens"] + t["completion_tokens"] == t["total_tokens"]
        totals[arm].update(calls=1, tokens=t["total_tokens"], input=t["prompt_tokens"],
                           output=t["completion_tokens"])
        strata[track][arm].update(calls=1, tokens=t["total_tokens"])
        stages[arm][stage] += 1

    stages = defaultdict(Counter)
    base = defaultdict(list)
    for f in (args.root/"work"/"calls").glob("*.json"):
        rec = read(f)
        if rec.get("answer") and rec["stage"] != "PersistJudge":
            label = rec["slot"].split("/")[0]
            if label in jobs:
                base[label].append(rec)
    for label, job in jobs.items():
        arm, i = job["method"], job["row_index"]
        key = f'{i:03d}-{job["slot"]}'
        track = cards[i]["track"]
        assert which.setdefault(key, track) == track
        strata[track][arm]["n"] += 1
        totals[arm]["n"] += 1
        if arm == "QAMC" and i not in keep:
            expect.add(key)
            continue
        score = read(args.root/"scores"/(label+".json"))
        b.validate(job, score)
        observed = Counter()
        aligned = False
        for rec in base[label]:
            add(arm, rec["stage"], rec, track)
            observed[rec["stage"]] += 1
            aligned |= b.fill.sha(rec["answer"]) == score["answer_sha256"]
        assert aligned and not (Counter(score["stages"][:-1])-observed), label
    print("Matched", len(jobs), "routed", len(expect), flush=True)
    assert len(jobs) == 2577 and len(expect) == 828
    prior = audit.archive.origins()
    frozen = audit.load("router_audit")["assignments"]
    draft = local_client(args.out)
    assert draft.api is None

    class Count:
        api = None

        def __init__(self, track):
            self.track = track
            self.seen = {}

        def ask(self, slot, stage, req):
            if stage == "PersistJudge":
                return draft.ask(slot, stage, req)
            wire = {k: v for k,v in req.items() if k not in ("stream","stream_options")}
            wire["model"] = b.fill.ACTIVE
            key = b.fill.sha([slot, wire])
            if key not in self.seen:
                value = draft.ask(slot, stage, req)
                for j in range(4):
                    rec = read(draft.cache/f"{key}-{j}.json")
                    if rec.get("answer"):
                        assert rec["key"] == key and rec["answer"] == value
                        assert rec["slot"] == slot
                        add("QAMC", stage, rec, self.track)
                        self.seen[key] = value
                        break
            return self.seen[key]

    cases = {}
    seen = set()
    for label,t,h,ref in audit.general.authority.assignments(args.root, args.assets):
        k = label.split("/")[-1]
        if label.startswith("rp/") or k not in expect:
            continue
        assert k not in seen
        seen.add(k)
        client = Count(which[k])
        system,v = u.general(client, label, t, h)
        answer,rating = audit.archive.retrieve(client,args.out,k,(system,v,h,None,ref),prior[k])
        props = []
        if audit.rule.draft_link.personal_links.candidate(v,h):
            props = encode(audit.general.LocalReferences(client,label),label,t,h)[1]
        concern = None
        if audit.claim.basis.eligible(v,h):
            token = b.fill.sha([t,h])[:24]
            check = audit.general.assess(client, token, t, h)
            assert check["link"] == read(args.out/audit.general.READ/(token+".json"))["link"]
            concern = check["link"]
        route = audit.rule.route(v,h,props,concern)
        if route != "keep":
            cases[k] = route,(v,h,answer,props,concern),rating,ref
        if len(seen) % 150 == 0:
            print("Confirmed drafts", len(seen), flush=True)
    assert seen == expect
    personal = audit.load("bound_check")["rows"]
    checks = {k:r for t in audit.claim.TOPICS for k,r in audit.load("judgment_"+t)["rows"].items()}
    # Isolate the track of each replayed edit while preserving the original assignments.
    assignments, counts = {}, Counter()
    for track in sorted(study_tracks):
        selected = {k:v for k,v in cases.items() if which[k] == track}
        with patch.object(audit, "drafts", return_value=(selected, personal, checks)), \
                patch.object(audit, "local_client", return_value=Count(track)):
            data = audit.replay(args)
        assignments.update(data["assignments"])
        counts.update(data["counts"])
    assert assignments == {k:v for k,v in frozen.items() if k in expect}
    for arm, overall in totals.items():
        for field in ("n", "calls", "tokens"):
            assert overall[field] == sum(s[arm][field] for s in strata.values())
    assert all(c["n"] == 859 and c["calls"] == sum(stages[m].values()) for m,c in totals.items())
    return dict(tasks=len(ids), totals=dict(totals), stages=dict(stages), review=counts,
                task_counts=study_tracks, strata=strata)


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("private", type=Path)
    p.add_argument("--save",action="store_true")
    opts = p.parse_args()
    result = report(opts.private.resolve())
    print(result)
    if opts.save:
        Path(__file__).with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
