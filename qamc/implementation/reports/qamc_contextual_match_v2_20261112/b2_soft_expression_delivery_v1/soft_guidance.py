"""Limit generated guidance for supportive evidence at the compact writer boundary."""
import hashlib
import json
from pathlib import Path
import re

NEGATIVE = re.compile(r"避免|不要|不得|不应|不推荐|排除|不安排|不必|无需|勿|禁止|剔除|避开|"
                      r"\b(?:avoid|exclude|omit|skip|without|never|do not|don.t|must not|should not)\b",
                      re.IGNORECASE)
SUFFIX = (Path(__file__).resolve().parent.parent/'b2_packet_writer_cross_v1/compact_suffix.txt').read_text()

def rewrite(wire, mode):
    if mode not in ('TARGET','COUNT'):
        raise ValueError('Unknown guidance policy')
    if not wire['messages'][0]['content'].endswith(SUFFIX):
        return wire
    packet = json.loads(wire['messages'][1]['content'])
    uses = packet['uses']
    guidance = uses.get('expression', {})
    positions = uses.get('influence', {}).get('positions', {})
    eligible = [i for i in guidance if positions.get(i)=='B']
    chosen = [i for i in eligible if NEGATIVE.search(guidance[i])]
    if not chosen:
        return wire
    if mode=='COUNT':
        chosen = sorted(eligible,key=lambda i:hashlib.sha256(('soft-guidance-v1/'+i).encode()).digest())[:len(chosen)]
    uses['expression'] = {i:s for i,s in guidance.items() if i not in chosen}
    user = {**wire['messages'][1],'content':json.dumps(packet,ensure_ascii=False)}
    return {**wire,'messages':[wire['messages'][0],user]}

def deliver(task, sources, request, mode):
    from compact_terminal import generate_candidate
    def callback(stage,wire):
        return request(stage, rewrite(wire,mode) if stage=='Writer' else wire)
    return generate_candidate(task,sources,callback)
