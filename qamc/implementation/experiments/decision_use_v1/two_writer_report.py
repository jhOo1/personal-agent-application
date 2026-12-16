"""Reconstruct the crossed generator/grader comparison on matched RPEval cases."""
import json
from collections import Counter
from pathlib import Path
from random import Random
from argparse import ArgumentParser

HERE=Path(__file__).resolve().parent
CELLS=("Qwen-Qwen","Qwen-GLM","DeepSeek-Qwen","DeepSeek-GLM")
METHODS=("RP-Reasoner","Des2Gen","MemAdapter","MemGate","QAMC")
REGIONS={"explicit":(0,300),"implicit":(300,600),"overall":(0,600),
         "explicit_multiple":(0,150),"explicit_single":(150,300),
         "implicit_multiple":(300,450),"implicit_single":(450,600)}


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    data=json.loads(path.read_bytes())
    if isinstance(data,dict):
        check(data["writers"]==["Qwen","DeepSeek"] and data["judge"]=="Qwen","Wrong primary grades")
        data=data["rows"]
    check(len(data)==600,"Require 600 presentations per arm")
    check([sum(r[1] for r in data[i:i+150]) for i in range(0,600,150)]==[803,150,803,150],
          "Unexpected split totals")
    check({r[0] for r in data}==set(range(185)),"Question mapping")
    return data


def assemble(qwen,deepseek,rp,ma,gate):
    sources=[read(path) for path in (qwen,deepseek or qwen,rp,ma,gate)]
    rows=[]
    for q,d,p,a,g in zip(*sources,strict=True):
        check(all(q[:2]==x[:2] for x in (d,p,a,g)),"Unmatched layouts")
        check(len(q)==len(d)==4 and len(p)==len(a)==len(g)==3,"Input dimension")
        pairs=q[2:]+(d[2:] if deepseek else [])
        check(all(len(v)==2 for v in pairs),"Missing comparison")
        methods=[p[2],[v[0] for v in pairs],a[2],g[2],[v[1] for v in pairs]]
        rows.append([*q[:2],*methods])
    return rows


def validate(data,cells=CELLS):
    for q,n,*arms in data:
        check(len(arms)==5 and all(len(a)==len(cells) for a in arms),"Unbalanced arms")
        for arm in arms:
            for obs in arm:
                k,ok,*severity=obs
                check(type(k)is int and 0<=k<=n and type(ok)is int and ok==int(k==n),
                      "Unresolved grades")
                check(len(severity)==6 and all(type(x) in (int,float) and 0<=x<=5 for x in severity),
                      "Invalid severity")


def effect(data,method,j):
    blocks=[[0,0] for i in range(185)]
    counts=Counter()
    for q,n,*arms in data:
        diff=arms[-1][j][1]-arms[method][j][1]
        counts[diff]+=1
        blocks[q][0]+=diff
        blocks[q][1]+=1
    rng=Random(20261215)
    boots=[]
    for _ in range(10000):
        d,b=map(sum,zip(*rng.choices(blocks,k=185)))
        boots.append(100*d/b)
    boots.sort()
    hist={0:1}
    for change,_ in blocks:
        new=Counter()
        for s,w in hist.items():
            new[s-change]+=w
            new[s+change]+=w
        hist=new
    net=counts[1]-counts[-1]
    p=sum(w for v,w in hist.items() if abs(v)>=abs(net))/2**185
    return dict(gains=counts[1],losses=counts[-1],pp=round(net/6,3),
                ci95=[round(boots[i],3) for i in (250,9750)],p=p)


def stats(data,j,m):
    tot=[sum(r[2+m][j][k] for r in data) for k in (0,1,2,4)]
    n=len(data)
    positions=sum(r[1] for r in data)
    return dict(n=n,positions=positions,hits=tot[0],correct=tot[1],Micro=round(100*tot[0]/positions,3),
                Macro=round(100*tot[1]/n,3),Sev=round(tot[2]/n,4),UPB=round(tot[3]/n,4))


def report(data,cells=CELLS):
    validate(data,cells)
    tests=[]
    out={}
    for j,key in enumerate(cells):
        cell=out[key]={}
        for m,method in enumerate(METHODS):
            record=cell[method]={s:stats(data[a:b],j,m) for s,(a,b) in REGIONS.items()}
            if method!="QAMC":
                record["macro_contrast"]=effect(data,m,j)
                tests.append(record["macro_contrast"])
    previous=0
    for i,t in enumerate(sorted(tests,key=lambda x:x["p"])):
        previous=max(previous,min(1.,(len(tests)-i)*t["p"]))
        t["holm"]=previous
    return out


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--primary",action="store_true")
    parser.add_argument("--assemble",type=Path,nargs=5,metavar=("QWEN","DEEPSEEK","RP","MA","GATE"))
    args=parser.parse_args()
    path=HERE/("two_writer_primary.json" if args.primary else "two_writer_scores.json")
    if args.primary:
        check(not args.assemble,"Separate primary replay from the full crossed comparison")
        if not path.exists():
            data=assemble(HERE/"ds_writer_main_scores.json",None,HERE/"rp_gate_rp_qwen.json",
                          HERE/"ma_transfer_primary.json",HERE/"rp_gate_memgate_qwen.json")
            validate(data,CELLS[::2])
            path.write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8")
    if args.assemble:
        data=assemble(*args.assemble)
        validate(data)
        path.write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8")
    print(json.dumps(report(read(path),CELLS[::2] if args.primary else CELLS),indent=2))
