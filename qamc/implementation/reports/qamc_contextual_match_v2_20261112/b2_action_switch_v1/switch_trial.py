from collections import Counter
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2_packet_writer_cross_v1'))
import trial as cross
from trial import ROOT,READ,sha,ext
sys.path.insert(0,str(HERE.parent/'b2_diet_query_specialist_replay_v1'))
from replay import load_panel

GUIDANCE={
'ORDINARY':'直接交付用户要的方案。结合当前任务和已提供的材料，给出明确、具体、可执行的建议及必要细节。考虑现实中可能遇到的问题，保留适用的限制和有用的选择，让人看完能照着做。按任务自然组织答案。',
'SWITCH':'直接交付用户要的方案。先落实一个可执行的主选择。若确有某个可观察条件会改变选择，把主选择、触发条件和切换后的具体行动放在同一处。若原选择违反适用限制，主方案就改用可行替代。没有真实分岔的地方直接给建议；不要凭空制造条件。'}

def writer(wire,arm):
    system=wire['messages'][0]
    return {**wire,'messages':[{**system,'content':system['content']+'\n\n'+GUIDANCE[arm]},wire['messages'][1]]}

def prepare():
    cards,grades,common,diet,_=load_panel()
    old=READ(ROOT/'b2_packet_writer_cross_v1_deployment/private/FROZEN.json')
    prev=READ(ROOT/'b2_packet_writer_cross_v1_deployment/private/SETTLED.json')
    assert sha(old)==prev['freeze']==READ(HERE.parent/'b2_packet_writer_cross_v1/DEPLOYMENT_REGISTRATION.json')['freeze']
    groups={};roster={};grid=[];bodies={}
    for u,a,h in sorted(old['grid'],key=lambda x:sha(['action-switch-dev-v1',x[0]])):
        if u not in common-diet:continue
        marks=[prev['scores'][u]['base'].get(t) for t in cross.TRACKS]
        if not all(marks):continue
        n=cards[u]['positions'];base=all(x['exact'] for x in marks)
        compact=grades[u]['current']==[n,n];spec=grades[u]['specialist']==[n,n]
        if cards[u]['stratum']=='all_A':k='all_A'
        elif not (base or compact):k='specialist_only' if spec else 'common_miss'
        elif not spec:k='reverse'
        elif base and compact:k='all_correct'
        else:continue
        seen=groups.setdefault(k,set());g=cards[u]['group']
        if g in seen or len(seen)>=4:continue
        seen.add(g);roster[u]=k
        for m in GUIDANCE:
            w=writer(old['bodies'][h],m)
            bodies[sha(w)]=w;grid.append([u,m,sha(w)])
    refs,gaps=cross.sources(bodies,old['service'],old['ids'])
    assert not gaps.get('index_hits_without_receipt_files')
    pin={'ids':old['ids'],'service':old['service'],'grid':grid,'bodies':bodies,'refs':refs,'roster':roster,
         'limits':{'Writer':len(bodies)-len(refs),**{t:len(grid) for t in cross.TRACKS}},
         'protocol':sha((HERE/'PROTOCOL.md').read_bytes())}
    ext.PROBE.freeze(cross.PIN,pin)
    ext.PROBE.freeze(cross.REG,{'freeze':sha(pin),'rows':len(roster),'groups':len(set.union(*groups.values())),
                                'strata':dict(Counter(roster.values())),'new_writers':len(bodies)-len(refs)})

if __name__=='__main__':
    cross.HERE=HERE
    cross.RUN=ROOT/HERE.name
    cross.PRIVATE=cross.RUN/'private'
    cross.PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    cross.PIN=cross.PRIVATE/'FROZEN.json'
    cross.REG=HERE/'REGISTRATION.json'
    with ext.PROBE.runner_lock(cross.RUN/'runner.lock'):
        {'freeze':prepare,'run':cross.run}[sys.argv[1]]()
