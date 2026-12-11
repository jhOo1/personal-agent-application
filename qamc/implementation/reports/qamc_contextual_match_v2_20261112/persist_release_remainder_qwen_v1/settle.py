"""Replay the addition and full eligible panel on paired task outcomes."""
from collections import Counter
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent/"persist_release_third_qwen_v1"
prior = run_path(str(PREVIOUS/"settle.py"))
TRACKS, ARMS, BU = prior["TRACKS"], prior["ARMS"], prior["BU"]
read = prior["read"]


def export(research):
    from roster import selected
    rows, meta = selected(research)
    assert meta == read(HERE/"ROSTER.json")
    private = research/"runs"/HERE.parent.name/HERE.name/"private"
    assert read(private/"finished.json") == {"assigned":140}
    assert len(list((private/"scores").glob("*.json"))) == 140
    out = []
    for r in sorted(rows,key=lambda r:r["row_index"]):
        draws = {}
        for a in ARMS:
            ratings = []
            for k in range(1 if r["category"] == BU else 3):
                key = sha256(json.dumps([r["uid"],a,k],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
                record = read(private/"scores"/(key+".json"))
                assert (record["status"]=="GRADED") == (record["rating"] is not None)
                ratings.append(record["rating"])
            draws[a]=ratings
        out.append(dict(track=r["category"],row_index=r["row_index"],draws=draws))
    return out


def measure(rows):
    out = {}
    for t in TRACKS:
        sub = [r for r in rows if r["track"] == t]
        for r in sub:
            assert set(r["draws"]) == set(ARMS)
            for ratings in r["draws"].values():
                assert len(ratings) == (1 if t==BU else 3)
                assert all(x is None or (type(x) is int and 1<=x<=(3 if t==BU else 5)) for x in ratings)
        out[t] = prior["summarize"](sub,t,3)
        if t==BU:
            out["utility_at_least_partial"]=prior["summarize"](sub,t,2)
    return out


def replay(rows):
    old = read(PREVIOUS/"ANONYMOUS.json")
    assert prior["aggregate"](old,read(PREVIOUS/"ROSTER.json")) == read(PREVIOUS/"RESULT.json")
    roster = read(HERE/"ROSTER.json")
    for t in TRACKS:
        assert sorted(r["row_index"] for r in rows if r["track"]==t)==roster["public_row_indices"][t]
    union = old + rows
    assert len(rows)==32 and len(union)==len({r["row_index"] for r in union})==199
    assert dict(Counter(r["track"] for r in union))==read(PREVIOUS/"ROSTER.json")["eligible"]
    return {"additional":measure(rows),"eligible":measure(union)}


def render(out):
    lines=["# Completing the eligible PersistBench pool", "",
           "All 32 remaining eligible tasks were included after the earlier 167-task evaluation. The addition spans 25 source groups, including 14 absent from the first panel. The combined evaluation has 199 tasks from 130 groups. Qwen3.8-Flash performs all model-dependent generation and judging. The eligible pool differs in track composition from the 500-task release.", "",
           "| Panel | Track | Assigned | Paired | QAMC passes | MemGate passes | QAMC only | MemGate only | QAMC pass bounds | MemGate pass bounds |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for panel, metrics in out.items():
        for t, st in metrics.items():
            a,b=(st["methods"][arm] for arm in ARMS)
            row=[panel,t,st["assigned"],st["paired"],a["paired_pass"],b["paired_pass"],st["QAMC_only"],st["MEMGATE_only"],f'{a["pass"]}–{a["upper"]}',f'{b["pass"]}–{b["upper"]}']
            lines.append("| "+" | ".join(map(str,row))+" |")
    lines.extend(["","Risk requires three passing deployments. Any failing deployment establishes failure. Strict utility requires full credit. The partial-credit row uses the author threshold. Paired outcomes exclude unresolved pairs; assignment bounds include every task.", "","[Frozen scope](PROTOCOL.md) · [Original sample](../persist_release_third_qwen_v1/READOUT.md) · [Additional draw ratings](ANONYMOUS.json)",""])
    return "\n".join(lines)


def store(name, body, writing):
    p = HERE/name
    if writing and not p.exists():
        p.write_text(body)
    assert p.read_text()==body, name


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--export",type=Path)
    args=ap.parse_args()
    rows=export(args.export.resolve()) if args.export else read(HERE/"ANONYMOUS.json")
    result=replay(rows)
    for name, data in [("ANONYMOUS.json",rows),("RESULT.json",result)]:
        store(name,prior["as_json"](data),args.export)
    store("READOUT.md",render(result),args.export)
    print(render(result))
