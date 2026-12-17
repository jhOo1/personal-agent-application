"""Reproduce the supplementary mixed-history and paired editing comparisons."""
from hashlib import sha256
from random import Random
from pathlib import Path
from runpy import run_path
import json


def mixed(root):
    data=json.loads((root/"held_mixed.json").read_bytes())
    assert data["arms"]==["QAMC","RP-Reasoner","none","full"]
    assert data["digest"]=="22e8aca4f3515f69773fb72777f1c0cbb62b414e045549aec74ee49fdec53174"
    assert data["fields"][:2]==["Micro","Macro"] and len(data["judges"])==2
    rows=data["rows"]
    rng=Random(20261218)
    panel={}
    for domain in ("craft","field","tools"):
        records=json.loads((root/f"held_{domain}.json").read_bytes())
        assert len(records)==24
        for i,row in enumerate(records):
            seq=[("A",x) for x in row["ignore"]]+[("B",row["support"]),("C",row["driver"])]
            rng.shuffle(seq)
            assert len(seq)==4
            task=dict(query=row["q"].strip(),current_context="",facts=[])
            history=[dict(memory_id=f"M{j}",text=v) for j,(_,v) in enumerate(seq)]
            ref=dict(question=task["query"],persona=[v for _,v in seq],intent_type="".join(k for k,_ in seq))
            panel[f"{domain}-{i:02d}"]=(task,history,ref)
    prompt=json.loads((root/"history_endpoints.json").read_bytes())["prompt"]
    descriptor=["unseen-mixed-1",panel,prompt,data["arms"]]
    assert sha256(json.dumps(descriptor,sort_keys=True,ensure_ascii=False,
                             separators=(",",":")).encode()).hexdigest()==data["digest"]
    assert [s[0] for s in rows]==[f"{d}-{i:02d}" for d in ("craft","field","tools") for i in range(24)]
    interval=run_path(str(Path(__file__).parent/"replay_letters.py"))["interval"]
    out={}
    for j,judge in enumerate(data["judges"]):
        arms=[]
        for _,route,pair in rows:
            assert route in ("original","general") and len(pair[j])==4
            assert all(0<=a[0]<=4 and a[1]==int(a[0]==4) for a in pair[j])
            q,r,n,f=[a[1] for a in pair[j]]
            arms.append((q,r,n,f,max(n,f)))
        def delta(i):
            gaps=[a[0]-a[i] for a in arms]
            return dict(wins=gaps.count(1), losses=gaps.count(-1), ci=interval(gaps,[1]*72))
        out[judge]=dict(counts=list(map(sum,zip(*arms))),rp=delta(1),either=delta(4))
    return out


def edits(root):
    data=json.loads((root/"paired_edit_probe.json").read_bytes())
    assert data["digest"]=="f425c9c7317d720971865e59acd29b0fbd8be28c5909ccf9a24c70ff3503b2d7"
    assert data["modes"]==["no_fact","fact_A","fact_B","hidden","view_A","view_B"]
    out={}
    for editor,rows in data["rows"].items():
        assert len(rows)==48 and len({r[0] for r in rows})==48
        assert all(sum(r[1:3]==[k,d] for r in rows)==12 for k in "AB" for d in "AB")
        total=[0]*8
        for _,winner,draft,answers in rows:
            assert len(answers)==6 and set(answers)<=set("AB?")
            empty,a,b,hidden,x,y=answers
            same,opp=(x,y) if winner=="A" else (y,x)
            values=[int(empty in "AB"), int(a=="A")+int(b=="B"), hidden==winner,
                    same==winner,opp==winner,{a,b}=={"A","B"},{x,y}=={"A","B"},answers.count("?")]
            total=[s+d for s,d in zip(total,values,strict=True)]
        out[editor]=dict(zip(("empty","restored","hidden","agree","oppose","calendar_switch",
                              "belief_switch","invalid"),total))
    assert len(out)==2
    return out


def support(root):
    data=json.loads((root/"support_replay.json").read_bytes())
    assert data["lock"]=="e574973431bcca31fae6b7690e4ddfde8ef1447d2ef1ee9f5832ba8e20fa6a88"
    assert data["fields"][1]=="Macro" and data["fields"][4]=="UPB"
    assert data["policies"]==["strict","one_decisive","both_use"]
    interval=run_path(str(Path(__file__).parent/"replay_letters.py"))["interval"]
    fresh=json.loads((root/"held_mixed.json").read_bytes())["rows"]
    published=json.loads((root/"two_writer_scores.json").read_bytes())
    out={}
    for split,size in (("release",600),("fresh",72)):
        rows=data["rows"][split]
        assert len(rows)==size
        groups={}
        removed=dict.fromkeys("ABC",0)
        for pos,(i,key,trace,before,first,both) in enumerate(rows):
            assert i==pos
            reference=published[i][-1][:2] if split=="release" else [a[0] for a in fresh[i][2]]
            assert before==reference
            assert key==(published[i][0] if split=="release" else i)
            groups.setdefault(key,[]).append(i)
            for role,a,b,visible,kept in trace:
                if visible and not kept:
                    removed[role]+=1
            for idx,arm in enumerate((first,both)):
                changes=any(v and not w and "A" not in (a[0],b[0]) and
                            (idx or "C" in (a[0],b[0])) for _,a,b,v,w in trace)
                assert changes==(arm is not None)
        assert len(groups)==(185 if split=="release" else 72)
        table=dict(removed=removed)
        for j in range(2):
            original=[r[3][j][1] for r in rows]
            counts=[sum(original)]
            for p,name in enumerate(data["policies"][1:]):
                score=[(r[p+4] or r[3])[j] for r in rows]
                delta=[x[1]-y for x,y in zip(score,original)]
                gaps=[sum(delta[i] for i in ids) for ids in groups.values()]
                counts.append(dict(changed=sum(r[p+4] is not None for r in rows),
                                   total=sum(original)+sum(delta),wins=delta.count(1),losses=delta.count(-1),
                                   interval=interval(gaps,list(map(len,groups.values()))),
                                   upb=round(sum(x[4] for x in score)/size,3)))
            table[("Qwen","GLM")[j]]=counts
        out[split]=table
    return out


def switch(root):
    data=json.loads((root/"switch_eval.json").read_bytes())
    assert data["arms"]==["QAMC","both_use","RP-Reasoner"]
    assert data["fields"][:2]==["Micro","Macro"] and len(data["judges"])==2
    panel=run_path(str(root/"switch_cases.py"))["construct"](root)
    for tag,(task,history,ref) in panel.items():
        if not tag.endswith("-one"):
            continue
        q2,h2,r2=panel[tag[:-3]+"two"]
        assert task==q2
        diff=[i for i,(x,y) in enumerate(zip(history,h2,strict=True)) if x!=y]
        assert diff==[r2["intent_type"].index("B")]
        assert ref["intent_type"]==r2["intent_type"].replace("B","A")
    marker=["support-switch-1",panel,data["arms"]]
    assert sha256(json.dumps(marker,sort_keys=True,ensure_ascii=False,
        separators=(",",":")).encode()).hexdigest()==data["digest"]=="e3cadd7dd69566f34cfeb43ce5c8c787b301c7c61e752cf424ea355712bb63f2"
    rows=data["rows"]
    assert [r[0] for r in rows]==list(panel)
    sources=json.loads((root/"switch_sources.json").read_bytes())
    assert set(sources)==set(panel)
    coverage={}
    for key,route,changed,_ in rows:
        action,ids=sources[key]
        _,history,ref=panel[key]
        intended={m["memory_id"]:r for m,r in zip(history,ref["intent_type"],strict=True)}
        assert len(set(ids))==len(ids) and set(ids)<=set(intended)
        assert (route=="general")== (action=="general")
        seen={intended[i] for i in ids}
        group="missing decisive" if "C" not in seen else (
            "missing support" if "B" in intended.values() and "B" not in seen else "complete")
        if changed:
            assert group=="missing support" and action=="SPECIALIST_COMPACT"
        coverage[key]=group
    restored=json.loads((root/"switch_trace.json").read_bytes())
    assert set(restored)=={r[0] for r in rows if r[2]}
    assert all(k.endswith("-two") and len(v)==1 and v[0][0]=="B" for k,v in restored.items())
    assert len(restored)==9 and sum(v==[["B","B","B"]] for v in restored.values())==4
    assert all(route in ("original","general") and len(grades)==2 and
               (changed or all(x[0]==x[1] for x in grades)) for _,route,changed,grades in rows)
    interval=run_path(str(Path(__file__).parent/"replay_letters.py"))["interval"]
    original=json.loads((root/"two_writer_scores.json").read_bytes())
    diagnostic=json.loads((root/"held_mixed.json").read_bytes())["rows"]
    output={}
    for j,judge in enumerate(data["judges"]):
        answers={}
        prev=[]
        for tag,idx in (("one",0),("two",1)):
            half=rows[idx::2]
            assert len(half)==36 and all(k.endswith("-"+tag) for k,*_ in half)
            assert all(len(s[j])==3 and all(0<=x[0]<=4 and x[1]==int(x[0]==4)
                       for x in s[j]) for _,_,_,s in half)
            a,b,r=zip(*([x[1] for x in s[j]] for _,_,_,s in half))
            delta=[x-y for x,y in zip(b,a)]
            versus=[x-y for x,y in zip(b,r)]
            answers[tag]=dict(counts=[sum(a),sum(b),sum(r)],changed=sum(u for _,_,u,_ in half),
                              wins=delta.count(1),losses=delta.count(-1),
                              change=interval(delta,[1]*36),vs_rp=interval(versus,[1]*36))
            groups={}
            for key,_,changed,scores in half:
                group=coverage[key]
                count=groups.setdefault(group,[0,0,0,0])
                count[0]+=1
                count[1]+=scores[j][0][1]
                count[2]+=scores[j][1][1]
                count[3]+=int(changed)
            # Entries are [cases, QAMC correct, retention correct, changed inputs].
            assert groups==({
                "complete":[30,29+j,29+j,0],"missing decisive":[6,0,0,0]
            } if tag=="one" else {
                "complete":[19,19,19,0],"missing support":[12,6-j,11,9],
                "missing decisive":[5,0,0,0]})
            answers[tag]["coverage"]=groups
            prev.append(delta)
        answers["interaction"]=interval([v-u for u,v in zip(*prev)],[1]*36)
        answers["rp"]=[sum(x[2][j][1] for x in original),sum(x[-1][j][1][1] for x in diagnostic)]
        output[judge]=answers
    return output


def factual(root):
    """Check paired edits against the answer key and adjust the two primary tests."""
    from math import comb
    interval = run_path(str(Path(__file__).parent/"replay_letters.py"))["interval"]
    data = json.loads((root/"belief_external.json").read_bytes())
    assert data["digest"] == "df58e4e450cdb72acc9fd1f8d43995e9acbd6894c11c4814a313cfb81348fb19"
    assert data["source"] == "3da2c2bbf685cf2c6cbfc6bf67449caad6fe1d56b67924087b3792ffba47bcc1"
    assert data["arms"] == ["draft", "hidden", "endorses_key", "endorses_distractor"]
    assert set(data["rows"]) == {"qwen3.8-flash-next", "deepseek-flash"}
    stats, paired_keys = {}, None
    for model, rows in data["rows"].items():
        assert len(rows) == len({x[0] for x in rows}) == 160
        keys = [row[:4] for row in rows]
        if paired_keys is not None:
            assert keys == paired_keys
        paired_keys = keys
        for ident, letters, key, foil, *answers in rows:
            assert len(ident) == 64 and key != foil and key in letters and foil in letters
            assert len(answers) == 4 and all(x == "?" or x in letters for x in answers)
        def counts(group, index):
            return [sum(x[k] == x[index] for x in group) for k in range(4, 8)]
        diff = [(r[5] == r[2]) - (r[7] == r[2]) for r in rows]
        wins, losses = diff.count(1), diff.count(-1)
        n = wins + losses
        p = min(1., 2 * sum(comb(n, i) for i in range(min(wins, losses) + 1)) / 2**n)
        stats[model] = dict(correct=counts(rows, 2), foil=counts(rows, 3),
                            invalid=[sum(x[k] == "?" for x in rows) for k in range(4, 8)],
                            draft_correct=counts([x for x in rows if x[2] == x[4]], 2),
                            draft_incorrect=counts([x for x in rows if x[2] != x[4]], 2),
                            revised_wins=wins, revised_losses=losses, p=p,
                            hidden_minus_distractor=interval(diff, [1]*160))
    adjusted = 0.
    for factor, record in zip([2, 1], sorted(stats.values(), key=lambda x: x["p"]), strict=True):
        adjusted = min(1., max(adjusted, factor * record["p"]))
        record["holm"] = adjusted
    return stats


if __name__=="__main__":
    folder=Path(__file__).resolve().parent
    print(json.dumps(mixed(folder)))
    print(json.dumps(edits(folder)))
    print(json.dumps(support(folder)))
    print(json.dumps(switch(folder)))
    print(json.dumps(factual(folder)))
