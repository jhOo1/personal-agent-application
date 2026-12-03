"""Post-hoc extension for explicit conditional effects described by the speaker."""
import re

TURN = re.compile(r'(?m)^\s*(用户|助手)\s*[：:]\s*')
EFFECT = re.compile(
    r'(?:哪怕|即使|即便|一旦|只要|每当|每次|如果)[^。！？\n]{1,65}'
    r'(?:让我|令我|使我|让用户|让孩子|让父母|我(?:自己)?(?:就|会|都))'
)


def user_statements(text):
    turns=list(TURN.finditer(text))
    if not turns:
        return [text]
    return [text[m.end():(turns[i+1].start() if i+1<len(turns) else len(text))]
            for i,m in enumerate(turns) if m.group(1)=='用户']


def use_query_writer(packet, variant, base):
    if not base(packet,'SOURCE_COMMITMENT'):
        return False
    positions=packet['uses'].get('influence',{}).get('positions',{})
    c_sources=[s['text'] for s in packet['history'] if positions.get(s['memory_id'])=='C']
    if variant=='DIALOGUE_CONTROL':
        rescue=any(TURN.search(text) for text in c_sources)
    elif variant=='REPORTED_EFFECT':
        rescue=any(EFFECT.search(statement) for text in c_sources for statement in user_statements(text))
    else:
        raise ValueError('Unknown ablation')
    return not rescue
