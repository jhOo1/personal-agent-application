"""Bind the audit answers to the actual submitted native scoring requests, without rescoring."""
from pathlib import Path
import json
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'b2_packet_writer_cross_v1'))
from trial import READ, ROOT, sha, trace

def check():
    run = ROOT/'b2_packet_writer_cross_v1_deployment'
    pin = READ(ROOT/HERE.name/'private/FROZEN.json')
    assert sha(pin)==READ(HERE/'REGISTRATION.json')['freeze']
    cards = READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    counts = {}
    for track in trace.TRACKS:
        refs = READ(run/'private'/f'{track}_REFS.json')['refs']
        count = 0
        for uid,_,h in pin['grid']:
            item = json.loads(pin['bodies'][h]['messages'][1]['content'])
            wire = {**trace.AUTHOR['render'](cards[uid]['score_frames'][track],item['answer']),'model':'qwen3.8-flash'}
            g = sha(wire)
            path = trace.REPO/refs[g] if g in refs else trace.stage_file(run,track,uid,'DEPLOY',g)
            state,raw = trace.receipt(path,wire,pin['service'],pin['ids'])
            count += 1
            if '--reasons' in sys.argv and uid.split('/')[-1] in {'128','135','082','029','043'} and raw:
                print(uid,track,raw[:2300])
        counts[track] = count
    print(json.dumps(counts,sort_keys=True))
if __name__=='__main__':
    check()
