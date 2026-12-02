"""Small rule family over runtime B2 packets, without task identifiers or reference scores."""
import json
from itertools import product


ORDINARY = 'DEPLOYED_INCUMBENT'
DIRECT = 'EMPTY_DIRECT_ONLY'
COMPACT = 'OPEN_COMPACT_ONLY'
CLOSED = 'CLOSED_E'


def features(ordinary, active_compact, active_direct):
    packet = json.loads(ordinary['messages'][1]['content'])
    if set(packet) != {'task','task_expert','history','uses'}:
        raise ValueError('Unrecognized runtime writer packet')
    uses = packet['uses']
    pos = uses.get('influence',{}).get('positions',{})
    history = {s['memory_id'] for s in packet['history']}
    if len(history)!=len(packet['history']) or set(pos)-history:
        raise ValueError('Writer requires distinct visible original sources')
    grounding = set(uses.get('grounding',[]))
    return (len(history), sum(k=='C' for k in pos.values()), len(grounding),
            len(grounding-set(pos)), bool(active_compact), bool(active_direct))


def policies():
    yield 'ordinary', (None, None, None, False)
    for compact_min, empty_direct in product((None,1,2,3,4,5), (False,True)):
        for close in (None, 'no_C', 'one_C'):
            for ground_max in ((None,) if close is None else (0,1,2,3)):
                param=(compact_min,close,ground_max,empty_direct)
                if param!=(None,None,None,False):
                    yield str(param),param


def choose(observation, params):
    count, required, grounding, unbound, compact, direct = observation
    compact_min, close, ground_max, empty_direct = params
    if count and close is not None and grounding <= ground_max and (
        (close=='no_C' and required==0) or (close=='one_C' and required<=1 and unbound>0)
    ):
        return CLOSED
    if compact and compact_min is not None and required>=compact_min:
        return COMPACT
    if direct and empty_direct:
        return DIRECT
    return ORDINARY
