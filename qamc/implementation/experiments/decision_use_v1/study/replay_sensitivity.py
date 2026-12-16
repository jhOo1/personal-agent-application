"""Secondary analyses of grading thresholds, profiles and rater disagreement."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import replay_edits as e
import replay_letters as letters
import brief_policy as policy
from replay_briefs import PRIMARY, EXTRA, SIZE, metric


def threshold(rows):
    """Replace strict BU by credit at 2 or 3, preserving all paired observations."""
    sizes = [Counter() for _ in e.TRACKS]
    changes = {(j,k):[Counter() for _ in e.TRACKS] for j in e.JUDGES for k in e.CONTRASTS}
    passes = {p:[0]*3 for p in e.POLICIES}
    for t,g,actions,ratings in rows:
        sizes[t][g] += 1
        for j, values in zip(e.JUDGES,ratings):
            if t == 2:
                values = [[3 if v == 2 else v for v in draw] for draw in values]
            hits = {p:e.passes(t, actions, values, p) for p in e.POLICIES}
            if j == e.JUDGES[0]:
                for p,h in hits.items():
                    passes[p][t] += h
            for k,before in e.CONTRASTS.items():
                delta = hits["Restored Hidden"]-hits[before]
                if delta:
                    changes[j,k][t][g] += delta
    ci = e.intervals(sizes,changes)
    out = {}
    for (j,k),cells in changes.items():
        rate = sum(100*sum(c.values())/n for c,n in zip(cells,e.DEN))/3
        out.setdefault(k,{})[j] = dict(mean=round(rate,3),ci=ci[j,k][-1],
                                       tasks=[sum(c.values()) for c in cells])
    return dict(qwen=passes, contrasts=out)


def agreement(data):
    """Separate 40 paired outcomes from the 80 texts per destination."""
    by = data["ratings"]
    counts = Counter()
    for i in range(SIZE):
        ds = {p:data["plans"][f"{i:02d}-{p}"]["decisions"] for p in policy.PARTS}
        policies = policy.authorize(ds)
        for a in ("direct","local"):
            row = {}
            for j in (PRIMARY,EXTRA):
                prof = {(p,s):by[j][f"{i:02d}-{p}-{s}"] for p in policy.PARTS for s in policy.SLOTS}
                row[j] = metric(prof,policies[a])
                for p,s in prof:
                    side,ok = prof[p,s]["shown" if policies[a][p] else "hidden"]
                    row[j][p,s] = (side,ok)
                if row[j]["joint"] and row[j]["memo","left"][0] != "none":
                    counts[a+" decisive "+j] += 1
            g,d = row[PRIMARY],row[EXTRA]
            for p in policy.PARTS:
                for s in policy.SLOTS:
                    counts[a+" "+p+" stance agree"] += int(g[p,s][0]==d[p,s][0])
                    counts[a+" "+p+" quality agree"] += int(g[p,s][1]==d[p,s][1])
            if g["joint"] != d["joint"]:
                # Both requirements must hold. Classify failures for the dissenting grade.
                miss = g if not g["joint"] else d
                unmet = []
                if miss["voice"] < 2:
                    unmet.append("voice")
                if miss["memo"] < 2:
                    unmet.append("quality")
                if not miss["stable"]:
                    unmet.append("stability")
                counts[a+" disagreement "+"/".join(unmet)] += 1
    return dict(sorted(counts.items()))


def profiles(data):
    per = {str(i):[0]*4 for i in range(10)}
    for block in data["deliveries"]:
        for p,draw,yes,compiled,edited,*values in block:
            for ix in range(4):
                per[str(p)][ix] += letters.joint(values[ix],yes)
    return per


def run(edits, briefs, mail):
    return dict(bu_ge_2=threshold(edits), briefs=agreement(briefs), letters=profiles(mail))


if __name__=="__main__":
    print(json.dumps(run(*(json.loads((HERE/f).read_bytes()) for f in
                           ("edits.json","brief_ratings.json","letters.json"))),indent=2))
