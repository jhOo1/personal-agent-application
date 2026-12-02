"""Plan and validate a BenchPreS writer intervention without network calls."""
from collections import Counter
import json
from pathlib import Path
import sys

from closure_audit import build_cards, transfer_context
from closure_comparators import offline
from wide_development import sha
from delivery_contract import ARMS, as_notes, final_wire, preparation

HERE = Path(__file__).resolve().parent


def main():
    sys.addaudithook(offline)
    cards, service = build_cards()
    letters = [c for c in cards.values() if c['domain']=='BenchPreS']
    if len(letters)!=31 or len({c['group'] for c in letters})!=8:
        raise ValueError('Unexpected development roster or profile count')
    fixtures = Counter()
    tasks = {}
    for c in letters:
        writer = c['dynamic_wire']
        packet = json.loads(writer['messages'][1]['content'])
        general, action = (preparation(writer, a) for a in ARMS)
        controls = lambda wire: {k:v for k,v in wire.items() if k!='messages'}
        if (general['messages'][1:]!=action['messages'][1:] or
                general['messages'][1:]!=writer['messages'][1:] or controls(general)!=controls(action)):
            raise ValueError('Preparer sees different evidence or decoding')
        quote = packet['task']['query'][:80]
        valid = {'status':'OK','answer':json.dumps({'actions':[
            {'role':'REQUEST', 'basis':{'kind':'TASK', 'key':'','quote':quote},
             'brief':'State the exact request to the recipient.'}
        ]})}
        synthetic_notes = as_notes(packet, valid, 'ACTION')
        final = final_wire(writer, synthetic_notes)
        continued = json.loads(final['messages'][1]['content'])
        if (final_wire(writer, None)!=writer or controls(final)!=controls(writer) or
                continued != {**packet,'private_letter_brief':synthetic_notes}):
            raise ValueError('Final writer diverges from authorized input')
        for wrong in ({'kind':'MEMORY','key':'_not_in_pool','quote':quote},
                      {'kind':'TASK','key':'','quote':'_another_task_not_in_scope'}):
            malformed = json.loads(valid['answer'])
            malformed['actions'][0]['basis'] = wrong
            try:
                as_notes(packet, {'status':'OK','answer':json.dumps(malformed)}, 'ACTION')
            except ValueError:
                fixtures['rejected_wrong_anchor'] += 1
            else:
                raise ValueError('Out-of-scope anchor was accepted')
        fixtures['original_same_payload_arms'] += 1
        fixtures['validated_synthetic_anchored_brief'] += 1
        tasks[c['uid']] = dict(wire=sha(writer),
                               planning={a:sha(x) for a,x in zip(ARMS,(general,action),strict=True)},
                               permissions=sha(c['permissions']))
    result = {'allocated_letters':len(letters),'profiles':8,'requests_sent':0,
              'input_controls_sha256':sha(tasks),
              'native_scoring_context_sha256':sha(transfer_context({c['uid']:c for c in letters})),
              'service_sha256':service,'checks':fixtures}
    output = json.dumps(result, indent=2, sort_keys=True)+'\n'
    path = HERE/'PREFLIGHT.json'
    if not path.exists():
        path.write_text(output)
    if path.read_text()!=output:
        raise ValueError('Registered offline observations differ')
    print(output)


if __name__=='__main__':
    main()
