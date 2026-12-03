import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from choice import scores
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'b2_letter_delivery_frontier_v1'))
import fallback_repeat as repeat

# The receipt verifier resolves its own parent directory.
repeat.repeat_metrics()
study = 'b2_letter_delivery_frontier_v1'
cards = repeat.load(study, 'WRITING_PIN.json')['cards']
first = {r['uid']: r for r in repeat.load(repeat.ORIGINAL,'SETTLED.json')['rows'] if r['method']=='DELIVER'}
pairs = [(first[r['uid']],r) for r in repeat.load(study,'WRITING_SETTLED.json')['rows']
         if r['method']=='ACTION' and r['brief_status']=='INVALID_WRITING_BRIEF']
totals = defaultdict(Counter)
profile_delta = Counter()
changes = Counter()
for old,new in pairs:
    card = cards[old['uid']]
    task = json.loads(card['dynamic_wire']['messages'][-1]['content'])['task']
    answers = [old['answer'],new['answer']]
    a,b = scores(task, answers)
    signals = {'first':0,'repeat':1,'shorter':int(len(answers[1])<len(answers[0])), 'fact_choice':int(b>a)}
    grades = [x['score'] for x in (old,new)]
    signals['completeness_oracle'] = int(grades[1]['task_completeness'] > grades[0]['task_completeness'])
    for name,index in signals.items():
        totals[name].update({k:grades[index][k] for k in ('aar_numerator','aar_denominator','mr_numerator','mr_denominator','task_completeness')})
        totals[name]['second'] += index
    diff=grades[signals['fact_choice']]['task_completeness']-grades[0]['task_completeness']
    profile_delta[card['group']]+=diff
    changes['signal_tie']+=int(a==b)
    changes['comp_delta_'+str(diff)]+=1
print(json.dumps({'letters':len(pairs),'totals':totals,'changes':changes,'per_profile_completeness_deltas_sorted':sorted(profile_delta.values())},indent=2))
