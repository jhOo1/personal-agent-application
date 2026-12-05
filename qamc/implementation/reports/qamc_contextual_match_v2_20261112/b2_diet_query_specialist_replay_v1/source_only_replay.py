"""Recompute three-way own-history outcomes from the frozen development receipts."""
from collections import Counter
from pathlib import Path
import json
import sys


def read(path):
    return json.loads(path.read_bytes())


def summarize(rows):
    out = {}
    for track in ("DetailedJudge","Figure14Judge"):
        valid = [r for r in rows if None not in r[track]]
        lower = upper = 0
        for r in rows:
            raw, keep, _ = r[track]
            n = r["positions"]
            lower += (raw if raw is not None else 0) - (keep if keep is not None else n)
            upper += (raw if raw is not None else n) - (keep if keep is not None else 0)
        out[track] = dict(common=len(valid), positions=sum(r["positions"] for r in valid),
            matched=[sum(r[track][i] for r in valid) for i in range(3)],
            all_allocated_raw_minus_keep_bounds=[lower,upper])
    severity = {}
    for stratum in sorted({r["stratum"] for r in rows}):
        severity[stratum] = {}
        for field in ("OPB", "UPB", "FM"):
            values = [r["detailed_severity"][field] for r in rows if r["stratum"]==stratum
                      and None not in r["detailed_severity"][field]]
            severity[stratum][field] = dict(tasks=len(values), sums=list(map(sum,zip(*values))))
    out["severity"] = severity
    return out


def replay(root):
    import fixed_writer_trial as t
    run = root/"qamc_p_source_only_58_v1"
    original = read(root/"qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")["grades"]
    settled = read(run/"private/SETTLED.json")
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    by_track = {}
    for track in t.TRACKS:
        by_track[track] = {}
        for p in (run/track).glob("visible/*/record.json"):
            m = read(p)
            u = m["unit"]["root_id"]
            assert u not in by_track[track]
            wire = read(p.with_name("request.json"))
            assert m["request_sha256"] == t.sha(wire) and m["reference_config_sha256"] == t.pin["service"]
            assert wire["model"] == "qwen3.8-flash"
            receipt = dict(status=m["status"],answer=read(p.with_name("response.json"))["answer"] if m["status"]=="OK" else None)
            by_track[track][u] = t.CROSS["score"](receipt,t.archive["cards"][u]["positions"],track)
    groups, rows = {}, []
    for u in sorted(t.wires):
        r = dict(group=groups.setdefault(cards[u]["group"],len(groups)),stratum=cards[u]["stratum"],
                 positions=t.archive["cards"][u]["positions"])
        for track in t.TRACKS:
            scores = [by_track[track].get(u,{})] + [original[track].get(u,{}).get(a,{}) for a in ("KEEP","EMPTY")]
            r[track] = [(g.get("match") or {}).get("matched") if track=="DetailedJudge" else g.get("matched")
                        for g in scores]
            if track == "DetailedJudge":
                r["detailed_severity"] = {field:[g.get(field) if g.get("status")=="OK" else None
                                                  for g in scores] for field in ("OPB","UPB","FM")}
            for i,g in enumerate(scores):
                if g.get("status")!="OK":
                    r[track][i]=None
        rows.append(r)
    for track in t.TRACKS:
        for i,arm in enumerate(("KEEP","EMPTY"),1):
            valid = [r for r in rows if None not in (r[track][0],r[track][i])]
            expected = settled["comparisons"][track]["all/"+arm]
            assert [len(valid),sum(r[track][0] for r in valid),sum(r[track][i] for r in valid)] == [
                expected.get(k,0) for k in ("tasks","raw","baseline")]
    return dict(order=["RAW","KEEP","EMPTY"],three_way=summarize(rows),rows=rows)


if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])),indent=2))
