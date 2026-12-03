"""Compare a source's predicted role with the strength of its original wording."""
import re

RESTRICT = re.compile(r'必须|绝不|坚决|不能接受|无法接受|一定要|只能|只接受|一概不|过敏|禁止|不能吃|不能用|不能去|不能有|不可接受')
SPEAKER = re.compile(r'(?:^|\n)\s*(用户|助手)\s*[:：]')


def user_evidence(record):
    parts = SPEAKER.split(record)
    if len(parts) == 1:
        return record
    return '\n'.join(parts[i+1] for i in range(1,len(parts),2) if parts[i]=='用户')


def routes(packet):
    methods = ('always_withdraw', 'any_strength', 'role_strength')
    if not isinstance(packet,dict) or not packet.get('history'):
        return dict.fromkeys(methods, 'QAMC')
    influence = packet.get('uses',{}).get('influence') or {}
    roles = influence.get('positions') or {}
    if not influence.get('hard_gate_open') or 'C' not in roles.values():
        return dict.fromkeys(methods, 'QAMC')
    strong = {m['memory_id'] for m in packet['history'] if RESTRICT.search(user_evidence(m['text']))}
    return {'always_withdraw':'EMPTY',
            'any_strength':'QAMC' if strong else 'EMPTY',
            'role_strength':'QAMC' if any(roles.get(i)=='C' for i in strong) else 'EMPTY'}
