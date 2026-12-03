"""Keep unified compact writing, test independent selection of optional B evidence."""
from pathlib import Path
import sys
import json
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2_packet_writer_cross_v1'))
import trial as cross
from trial import READ,ROOT,sha,ext
from diet_habit_policy import modify

def intervene(wire, other, method):
    packet=json.loads(wire['messages'][1]['content'])
    assert packet['task']==other['task'] and packet['task_expert']==other['task_expert']
    positions=packet['uses'].get('influence',{}).get('positions',{})
    pool=[s['memory_id'] for s in packet['history'] if positions.get(s['memory_id'])=='B']
    second={s['memory_id']:s['text'] for s in other['history']}
    for s in packet['history']:
        if s['memory_id'] in second:
            assert second[s['memory_id']]==s['text']
    remove=[i for i in pool if i not in second]
    if method=='COUNT':
        remove=sorted(pool,key=lambda i:sha(['shared-B-count-v1',i]))[:len(remove)]
    elif method!='SHARED':
        raise ValueError(method)
    if not remove:
        return wire
    p=modify(packet,'MASK',remove)
    return {**wire,'messages':[wire['messages'][0],{'role':'user','content':json.dumps(p,ensure_ascii=False)}]}

def prepare():
    parent=ROOT/'b2_packet_writer_cross_v1/private'
    old=READ(parent/'FROZEN.json')
    assert sha(old)==READ(HERE.parent/'b2_packet_writer_cross_v1/REGISTRATION.json')['freeze']
    wires={(u,a):old['bodies'][h] for u,a,h in old['grid']}
    grid=[];bodies={};counts=Counter()
    for u in sorted({u for u,a in wires}):
        w=wires[u,'QS']
        other=json.loads(wires[u,'SS']['messages'][1]['content'])
        pair=[intervene(w,other,m) for m in ('SHARED','COUNT')]
        if pair[0]==w:
            assert pair[1]==w
            continue
        counts['trigger']+=1
        counts['distinct']+=pair[0]!=pair[1]
        for m,v in zip(('SHARED','COUNT'),pair,strict=True):
            h=sha(v);grid.append([u,m,h]);bodies[h]=v
    refs,gaps=cross.sources(bodies,old['service'],old['ids'])
    assert not gaps.get('index_hits_without_receipt_files')
    pin={'ids':old['ids'],'service':old['service'],'grid':grid,'bodies':bodies,'refs':refs,
         'limits':{'Writer':len(bodies)-len(refs),**{t:len(grid) for t in cross.TRACKS}},
         'protocol':sha((HERE/'PROTOCOL.md').read_bytes())}
    ext.PROBE.freeze(cross.PIN,pin)
    ext.PROBE.freeze(cross.REG,{'freeze':sha(pin),'panel':len(wires)//4,'unique':len(bodies),'cached':len(refs),**counts})

if __name__=='__main__':
    cross.HERE=HERE
    cross.RUN=ROOT/HERE.name
    cross.PRIVATE=cross.RUN/'private'
    cross.PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    cross.PIN=cross.PRIVATE/'FROZEN.json'
    cross.REG=HERE/'REGISTRATION.json'
    with ext.PROBE.runner_lock(cross.RUN/'runner.lock'):
        if sys.argv[1]=='freeze':prepare()
        elif sys.argv[1]=='run':cross.run()
        else:raise ValueError(sys.argv[1])
