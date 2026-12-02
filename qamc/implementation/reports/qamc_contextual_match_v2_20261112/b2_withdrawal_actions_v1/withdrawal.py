"""Intervene after the original B2 gate decision, on one named source only."""
from copy import deepcopy
import json
import re

from diet_trial import change_wire
from wide_development import sha

ARMS=('REMOVE_SOURCE','SOFTEN_SOURCE')
OPTIONAL='This source is optional support for a delegated choice. Use it only when applicable. It establishes no requirement by itself.'


def require(ok,message):
    if not ok:
        raise ValueError(message)


def variants(wire,mid,sources):
    original=json.loads(wire['messages'][1]['content'])
    require(set(original)=={'task','task_expert','history','uses'} and
            set(original['uses'])<={'influence','grounding','expression'},'Unexpected source-bearing packet field')
    uses=original['uses']
    influence=uses['influence']
    require(set(influence)=={'hard_gate_open','positions'} and influence['hard_gate_open'] and
            [k for k,v in influence['positions'].items() if v=='C']==[mid] and
            mid in uses['expression'],'Wrong sole necessary vote or source guidance')
    text=next(s['text'] for s in original['history'] if s['memory_id']==mid)
    expression=uses['expression'][mid]
    other_ids={s['memory_id'] for s in original['history'] if s['memory_id']!=mid}
    require(other_ids and all(set(s)=={'text','memory_id'} for s in original['history']),
            'Unexpected history record shape')
    pattern=re.compile(r'(?<![a-zA-Z0-9_])'+re.escape(mid)+r'(?![a-zA-Z0-9_])')
    expected_others={k:v for k,v in uses['expression'].items() if k!=mid}
    other_guides='\n'.join(expected_others.values())
    require(not pattern.search(other_guides) and expression not in other_guides and text not in other_guides,
            'Another retained instruction contains the removed source ID, text, or guidance')
    corroboration='\n'.join([original['task']['query'],original['task']['current_context'],
                              *original['task']['facts'],*[s['text'] for s in original['history'] if s['memory_id']!=mid]])
    # An eight-character verbatim run exclusive to the dropped source is a diagnostic only.
    # A matching source-independent task plan is verified separately from its actual original physical input.
    exclusive={text[i:i+8] for i in range(len(text)-7) if text[i:i+8].strip() and text[i:i+8] not in corroboration}
    echoes=sum(p in other_guides for p in exclusive)
    result={}
    for arm in ARMS:
        pkt=deepcopy(original)
        u=pkt['uses']
        u['influence']['hard_gate_open']=False
        if arm=='REMOVE_SOURCE':
            pkt['history']=[s for s in pkt['history'] if s['memory_id']!=mid]
            u['influence']['positions'].pop(mid)
            u['expression'].pop(mid)
            if 'grounding' in u:
                u['grounding']=[k for k in u['grounding'] if k!=mid]
            fixed=[s for s in sources if s['memory_id']!=mid]
            require(not pattern.search(json.dumps(pkt,ensure_ascii=False)) and
                    all(v not in json.dumps(pkt,ensure_ascii=False) for v in (text,expression)),
                    'Removed source still appears on the writer input')
        else:
            u['influence']['positions'][mid]='B'
            u['expression'][mid]=OPTIONAL
            fixed=sources
        require({k:v for k,v in u['expression'].items() if k!=mid}==expected_others and
                {k:v for k,v in u['influence']['positions'].items() if k!=mid}==
                {k:v for k,v in influence['positions'].items() if k!=mid} and
                [s for s in pkt['history'] if s['memory_id']!=mid]==
                [s for s in original['history'] if s['memory_id']!=mid] and
                [k for k in u.get('grounding',[]) if k!=mid]==[k for k in uses.get('grounding',[]) if k!=mid] and
                pkt['task_expert']==original['task_expert'] and pkt['task']==original['task'],
                'Another admitted use, task or plan changed')
        actual=change_wire(wire,pkt)
        require(actual['messages'][0]==wire['messages'][0] and
                {k:v for k,v in actual.items() if k!='messages'}=={k:v for k,v in wire.items() if k!='messages'},
                'Changed writer or decoding controls')
        result[arm]=(actual,pkt,fixed)
    return result,{'original_grounding':mid in uses.get('grounding',()),'original_expression':True,
                   'other_sources':len(other_ids),'retained_guidance_exclusive_8grams':echoes,
                   'removed_guide':sha(expression),'source':sha(text),'other_guidance':sha(expected_others)}
