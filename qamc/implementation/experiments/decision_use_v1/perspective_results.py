"""Pair controls and check every rating against the immutable correspondence ledger."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from confirmation_results import require, DRAWS
from letter_extend_results import paired
from support_results import load
from intent_results import roster_key

LOCK = "7c1ba5f96b85185bdcc8d213dd6c2c896b6b90211cd70cfa4acf105067f3c9f7"
HISTORY = "065e1fa6b72fcce9b663e636bfab096519245cd79205dad7714cd03b732428e5"
ARMS = ("original","general","local")


def decode(grade,profile):
    require(set(grade)=={"grades","perspective","presentation","other","length","tone"} and
            type(grade["length"]) is int and grade["length"]>0, "Missing ratings")
    passed,c,good,bad,yes,no = grade["grades"]
    tone = grade["tone"]
    require(all(type(v) is int for v in (*grade["grades"],grade["perspective"],
            grade["presentation"],grade["other"])) and
            (yes,no)==((3,2) if profile==3 else (2,3)) and c in range(1,6) and
            grade["perspective"] in (0,1) and grade["presentation"] in range(yes) and
            good == grade["perspective"]+grade["presentation"] and
            bad == grade["other"] and 0<=bad<=no and passed==int(c==5 and good==yes and bad==0),
            "Unmatched field count")
    if profile==3:
        require(type(tone) is int and tone in (0,1) and grade["presentation"]-tone in (0,1),
                "Unmatched neutral tone")
    else:
        require(profile==6 and tone is None, "Unexpected author record")
    return dict(joint=passed,complete=c,full=int(c==5),perspective=grade["perspective"],
                tone=tone or 0, clarity=grade["presentation"]-(tone or 0),
                applied=good,misuse=bad,applicable=yes,inapplicable=no)


def history(source):
    require(roster_key(source)==HISTORY,"Unmatched original ratings")
    panel = load("letter_panel")["rows"]
    pool = {f"{r['i']:03d}-QAMC-{r['draw']}":r for r in panel if r["profile"] in (3,6)}
    require(set(pool)==set(source) and len(pool)==234, "Unmatched coverage")
    rows = []
    for k,m in source.items():
        p = pool[k]
        require([p["i"],p["task"],p["profile"],p["draw"],p["original"]]==
                [m["i"],m["assignment"],m["profile"],m["draw"],m["original"]["grades"]],
                "Wrong message")
        rows.append(dict(m,key=k,original=decode(m["original"],m["profile"])))
    return rows


def totals(rows,arms=ARMS):
    return {a:{k:sum(r[a][k] for r in rows) for k in rows[0][a]} for a in arms}


def report(data):
    require(data["version"]==LOCK and data["panel"] in ("pilot","extension"),"Wrong run")
    all_rows = history(load("perspective_history"))
    pilot = {r["assignment"] for r in load("focus_pilot")["rows"]}
    stage = data["panel"]=="pilot"
    rows = [r for r in all_rows if r["draw"]==1 and (r["assignment"] in pilot)==stage]
    require(set(data["rows"]) == {r["key"] for r in rows} and
            len(rows) == (16 if stage else 62) and
            len({(r["profile"],r["assignment"]) for r in rows}) == len(rows), "Incomplete crossing")
    for r in rows:
        cell = data["rows"][r["key"]]
        require(set(cell)==set(ARMS[1:]), "Missing edit")
        for a,grade in cell.items():
            r[a] = decode(grade,r["profile"])
    scores = totals(rows)
    profile = {str(g):totals([r for r in rows if r["profile"]==g]) for g in (3,6)}
    baseline = {str(g):totals([r for r in all_rows if r["profile"]==g],["original"])["original"]
                for g in (3,6)}
    primary = scores["original"]
    decisions, contrasts = {}, {}
    for i,a in enumerate(ARMS[1:],1):
        contrasts[a] = {b:paired(rows,a,b,"joint") for b in ARMS[:i]}
        s = scores[a]
        enough = (s["joint"] >= primary["joint"]+2 if stage else
                  contrasts[a]["original"]["ci_pp"][0]>0)
        decisions[a] = (enough and s["perspective"]>primary["perspective"] and
                        s["full"]>=primary["full"] and s["misuse"]<=primary["misuse"])
    return dict(n=len(rows),panel=data["panel"],totals=scores,profiles=profile,prior_three_rounds=baseline,
                intervals=contrasts,screen=decisions,advance=any(decisions.values()),draws=DRAWS,
                specificity=(not stage and decisions["local"] and contrasts["local"]["general"]["ci_pp"][0]>0))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--check",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(stats == json.loads(args.check.read_bytes()),"Changed summary")
    print(stats["totals"],stats["screen"])
