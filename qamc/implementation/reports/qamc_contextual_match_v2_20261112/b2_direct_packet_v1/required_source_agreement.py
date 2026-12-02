"""Report independent behavior readouts before the model-grading phase."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from closure_comparators import offline
from required_source_delivery import ASSIGNMENT, USE, materialize
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent
CHECKS = ('unjustified_scope','satisfies_condition','usable_delivery')
VALUES = {'yes','no','unclear','not_applicable'}


def verify_answer(review, answer):
    if answer is None:
        if review != {'answer_status':'missing'}:
            raise ValueError('Unexpected rating on missing writing delivery')
        return False
    if (set(review)!={'answer_status','source_use',*CHECKS} or review['answer_status']!='delivered'
            or review['source_use'] not in USE or any(review[x] not in VALUES for x in CHECKS)):
        raise ValueError('Invalid blind rating')
    return True


def read_report(binding, answers, assignment, ratings):
    totals = defaultdict(Counter)
    decode = {}
    for case, entry in binding['cases'].items():
        if (any(v[case].keys()!=assignment[case].keys() for v in ratings.values())
                or set(assignment[case].values()) != set(ASSIGNMENT)):
            raise ValueError('Incomplete opaque arm readout')
        topic = entry['class']
        result = {}
        for symbol, arm in assignment[case].items():
            delivery = answers[case]['answers'][symbol]
            reviews = {name:r[case][symbol] for name,r in ratings.items()}
            observed = [verify_answer(v,delivery) for v in reviews.values()]
            for group in (topic,'all'):
                acc = totals[group]
                acc[f'{arm}/slots'] += 1
                acc[f'{arm}/delivered'] += all(observed)
                if all(observed):
                    for field in ('source_use',*CHECKS):
                        first,second = (v[field] for v in reviews.values())
                        acc[f'{arm}/{field}/exact_agreement'] += first==second
                        if first==second:
                            acc[f'{arm}/{field}/agreed_{first}'] += 1
                        for name,review in reviews.items():
                            acc[f'{arm}/{name}/{field}/{review[field]}'] += 1
            result[arm] = reviews
        decode[case] = {'class':topic,'arms':result}
    return dict(totals), decode


def main():
    sys.addaudithook(offline)
    driver = run_path(str(HERE/'trial.py'))
    pin = READ(driver['PIN'])
    target=driver['PRIVATE']/'required_source_reader'
    binding, inputs, assignment = (READ(target/f) for f in ('BINDING.json','INPUTS.json','ANSWER_ARM_MAP.json'))
    if (binding['freeze']!=READ(driver['REG'])['freeze'] or binding['freeze']!=sha(pin) or
            binding['intake_sha256']!=sha(inputs) or binding['cases'].keys()!=inputs.keys()):
        raise ValueError('Wrong masked sample')
    answers, observed_arms, waiting = materialize(driver,pin,binding,inputs,target)
    if waiting or assignment!=observed_arms or answers!=READ(target/'DELIVERIES.json'):
        raise ValueError('The answers were not reproduced from physical writer receipts')
    ratings={key:READ(target/file) for key,file in (
        ('first','READOUT.json'),('second','SECOND_READOUT.json'))}
    if any(x.keys()!=answers.keys() for x in ratings.values()):
        raise ValueError('Unrecognized case selection')
    aggregate,cases=read_report(binding,answers,assignment,ratings)
    report={'study':sha(pin),'intake_sha256':binding['intake_sha256'],
            'readout_sha256':{k:sha(v) for k,v in ratings.items()},
            'new_cloud_requests_for_behavior_readout':0,
            'reviewer_type':'two independent masked GPT-6.2-Astra high readers',
            'source_groups':len({v['group'] for v in binding['cases'].values()}),
            'masked_response_pairs':len(answers),
            'aggregate':aggregate,'decoded_cases':cases}
    output=json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
    public=HERE/'REQUIRED_SOURCE_AGREEMENT.json'
    if not public.exists():
        with public.open('x') as f:
            f.write(output)
    if output!=public.read_text():
        raise ValueError('Stored behavior result disagrees with private verified ratings')
    print(output)


if __name__=='__main__':
    main()
