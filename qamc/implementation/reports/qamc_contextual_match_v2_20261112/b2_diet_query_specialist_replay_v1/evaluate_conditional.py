from collections import Counter
import json
from conditional import choose,RULES
from replay import load_panel

def main():
    cards,grades,common,diet,_=load_panel()
    blocks=[]
    for u in sorted(grades):
        c=cards[u]
        keys={('source',c['group']),('task',json.dumps(c['task'],sort_keys=True))}
        indices=[i for i,(k,_) in enumerate(blocks) if keys & k]
        members={u}
        for i in reversed(indices):
            old,group=blocks.pop(i)
            keys.update(old)
            members.update(group)
        blocks.append((keys,members))
    def run(u,r):
        return grades[u][choose(cards[u]['task']['query'],r)]
    def fit(us):
        def key(r):
            gains=[sum(run(u,r)[i]-grades[u]['dispatch'][i] for u in us) for i in range(2)]
            return min(gains),sum(gains)
        return max(RULES,key=key)
    held={}
    voted=Counter()
    for _,group in blocks:
        if group & common:
            rule=fit(common-group)
            voted[rule]+=1
            held.update({u:run(u,rule) for u in common & group})
    full=fit(common)
    methods={'baseline':{u:grades[u]['dispatch'] for u in common},
             'specialist':{u:grades[u]['specialist'] for u in common},'held':held,
             'refit':{u:run(u,full) for u in common}}
    pairs=[(u,v) for u in common if cards[u]['stratum']=='all_A' for v in common
           if cards[v]['stratum']!='all_A' and cards[u]['task']==cards[v]['task'] and cards[u]['sources']!=cards[v]['sources']]
    def passed(row,p):
        return all(row[u]==[cards[u]['positions']]*2 for u in p)
    result={'rows':len(common),'positions':sum(cards[u]['positions'] for u in common),'pairs':len(pairs),
            'blocks':len(blocks),'fold_choices':voted,'refit_rule':full,'outcomes':{},'non_diet_overlap':{}}
    for name,row in methods.items():
        result['outcomes'][name]=[sum(row[u][i] for u in common) for i in range(2)]+[sum(passed(row,p) for p in pairs)]
    for p in pairs:
        if p[0] in diet:continue
        k='/'.join(str(int(passed(methods[m],p))) for m in ['baseline','specialist'])
        out=result['non_diet_overlap']
        out[k]=out.get(k,0)+1
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':
    main()
