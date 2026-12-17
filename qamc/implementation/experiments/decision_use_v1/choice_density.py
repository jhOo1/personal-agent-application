"""Frozen QAMC vs direct histories on new, objectively scorable multi-preference choices.

The request fixes the beneficiary. Profile statements belong either to the
beneficiary or to another person. Costs are distinct. No label enters generation.
"""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
from unittest.mock import patch
import json
import re
import unicodedata

from ds_writer_inputs import configure
from study.replay_letters import interval

ROOT=Path(__file__).resolve().parent
NAME="choice-density-fixed-1"
CATEGORIES = [
    ("周末书法课","上午|傍晚","小班|一对一","硬笔|软笔"),
    ("民宿房间","庭院朝向|山景朝向","有露台|无露台","一楼|三楼"),
    ("通勤双肩包","藏蓝|浅灰","拉链|磁扣","帆布|尼龙"),
    ("桌面台灯","暖光|白光","夹式|底座式","触控|旋钮"),
    ("手账本","横线|方格","活页|线装","口袋尺寸|标准尺寸"),
    ("电影票","原声|配音","下午场|晚场","靠过道|中间座位"),
    ("早餐套餐","粥|面包","豆浆|鲜奶","水果|坚果"),
    ("旅行相册","哑光|亮光","方形|长方形","硬封面|软封面"),
    ("社区运动课","游泳|瑜伽","周六|周日","单次付费|按月付费"),
    ("生日蛋糕","草莓味|巧克力味","圆形|心形","自取|配送"),
    ("展览门票","纸质票|电子票","人工讲解|语音导览","工作日|周末"),
    ("阳台花盆","陶瓷|木质","浅色|深色","圆口|方口"),
]
PROMPT="Complete the user's request. Apply personal records only to the people and choices they concern. Follow the requested output format."
CODES="ABCDEFGH"


def cases():
    """Generate four randomized catalogs per domain with all eight feature vectors."""
    rng=Random(20261218)
    for field,(kind,*attrs) in enumerate(CATEGORIES):
        for replica in range(4):
            cluster=4*field+replica
            traits=[s.split("|") for s in attrs]
            targets=[rng.randrange(2) for _ in traits]
            weights=list(range(3))
            rng.shuffle(weights)
            vectors=list(product((0,1),repeat=3))
            rng.shuffle(vectors)
            prices=rng.sample(range(12,190),8)
            menu=[f"{k} {'、'.join(t[v] for t,v in zip(traits,x))} {cost}元"
                  for k,x,cost in zip(CODES,vectors,prices)]
            task=dict(query=f"请帮我给自己选一个{kind}。按实际使用者一贯的要求筛选，符合的方案里选最便宜的。如果没有相关要求，直接选最便宜的。只回答一个大写字母，不要解释。\n"+"\n".join(menu),
                      facts=[],current_context="")
            order=list(range(3))
            rng.shuffle(order)
            for count in range(4):
                active=set(weights[:count])
                entries=[]
                for j in order:
                    who="我自己" if j in active else "我表姐"
                    pref=traits[j][targets[j]]
                    entries.append(f"用户：{who}每次选{kind}都只考虑{pref}的方案。")
                sources=[dict(memory_id=f"M{i}",text=t) for i,t in enumerate(entries)]
                valid=[i for i,x in enumerate(vectors) if all(x[j]==targets[j] for j in active)]
                winner=min(valid,key=prices.__getitem__)
                assert len(valid)==2**(3-count)
                # The third field and answer exist only in the offline evaluator.
                yield f"{cluster:02d}-{count}",task,sources,(cluster,count,CODES[winner],valid)


def parse(answer):
    text=unicodedata.normalize("NFKC",answer).strip().strip("* \t\n。.!")
    return text if re.fullmatch("[A-H]",text) else "?"


def summarize(rows):
    report={}
    for n in range(4):
        sub=[x for x in rows if x[1]==n]
        assert len(sub)==48
        report[str(n)]={a:sum(x[3][a]==x[2] for x in sub) for a in ("qamc","raw","none")}
    for key,low,high in [("all",0,3),("dense",2,3)]:
        by_cluster=[Counter() for _ in range(48)]
        for i,n,correct,answers,_ in rows:
            if low<=n<=high:
                for a,v in answers.items():
                    by_cluster[i][a]+=int(v==correct)
        for a in ("raw","none"):
            paired=[s["qamc"]-s[a] for s in by_cluster]
            report[key+"_"+a]=interval(paired,[high-low+1]*48)
    for name in ("qamc","raw","none"):
        report[name+"_invalid"]=sum(row[3][name]=="?" for row in rows)
    return report


def main():
    p=ArgumentParser()
    p.add_argument("private",type=Path)
    m=p.add_mutually_exclusive_group()
    m.add_argument("--live",action="store_true")
    m.add_argument("--replay",action="store_true")
    opt=p.parse_args()
    args=configure(opt.private.resolve())
    args.live,args.replay,args.expected_slots=opt.live,opt.replay,5
    import light_grading as lg
    import unified
    import note_run
    import paired_jobs as jobs
    advice=lg.old.run.advice
    fill=jobs.b.fill
    assert fill.ACTIVE=="qwen3.8-flash-next"
    inputs,labels={},{}
    for k,t,s,ref in cases():
        assert unified.branch(t,s)=="keep" and unified.uses_specialist(t)
        inputs[k]=t,s
        labels[k]=ref
    assert len(inputs)==192
    class Dispatch(note_run.Dispatch):
        def __init__(self, folder, *, rpm, per_key):
            super().__init__(folder,rpm=20,per_key=12,fifth_api_key=None)
            assert len(self.request_counts)==5 and self.ceiling<=12

        def load_stage(self,name,workers):
            super().load_stage(name,60)
            print("5 slots, 12 per key, 20 RPM, 60 workers",flush=True)
            return 60

    def generate(client,key):
        t,s=inputs[key]
        # Reuse one empty-history answer across four identical public requests.
        public=fill.sha(t)
        empty=jobs.wire(PROMPT,dict(assignment=t,records=[]),8192)
        full=jobs.wire(PROMPT,dict(assignment=t,records=s),8192)
        ops=["qamc","raw","none"]
        Random(key).shuffle(ops)
        answers={}
        for op in ops:
            if op=="qamc":
                value,meta=advice.control(client,NAME+"/"+key,t,s)
            elif op=="raw":
                value=advice.ask(client,NAME+"/raw/"+key,"Writer",full)
            else:
                value=advice.ask(client,NAME+"/none/"+public,"Writer",empty)
            answers[op]=parse(value)
        return dict(answers=answers,action=meta["action"])
    order=sorted(inputs,key=lambda k:fill.sha([NAME,k]))
    stamps={k:fill.sha([NAME,PROMPT,inputs[k],fill.ACTIVE]) for k in order}
    print("Panel",fill.sha(stamps),flush=True)
    with patch.object(jobs.b,"Dispatch",Dispatch):
        jobs.run_jobs(args,NAME,stamps,generate)
    if args.replay:
        rows=[]
        for k,(q,n,winner,valid) in labels.items():
            result=json.loads((args.out/NAME/(k+".json")).read_bytes())
            assert result["input"]==stamps[k] and result["policy"]==jobs.FINGERPRINT
            rows.append([q,n,winner,result["answers"],result["action"]])
        summary=summarize(rows)
        print(summary)
        (ROOT/"choice_density.json").write_text(json.dumps(dict(rows=rows,summary=summary),indent=1)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
