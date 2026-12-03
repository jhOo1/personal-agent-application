"""Partition masked cases among three qualitative readers before any score is inspected."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
READER = HERE.parents[2] / 'runs' / HERE.parent.name / HERE.name / 'private/analysis/reader'
COUNT = 3


def read(path):
    return json.loads(path.read_bytes())


def write_fixed(path, data):
    if path.is_file():
        if read(path) != data:
            raise ValueError('Previously recorded reader material differs')
        return
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def partition(root):
    packets, form = (read(root / name) for name in ('PACKETS.json','REVIEW_TEMPLATE.json'))
    ids = sorted(row['case'] for row in packets['cases'])
    if len(ids)!=len(set(ids)) or ids!=sorted(row['case'] for row in form['cases']):
        raise ValueError('Reader template and packet roster disagree')
    for i in range(COUNT):
        allowed=set(ids[i::COUNT])
        folder=root/f'group_{i+1}'
        folder.mkdir(exist_ok=True)
        for name, data in [('PACKETS.json',packets),('REVIEW_TEMPLATE.json',form)]:
            write_fixed(folder/name,{**data,'cases':[c for c in data['cases'] if c['case'] in allowed]})
        print(i+1,len(allowed))


def combine(root):
    form=read(root / 'REVIEW_TEMPLATE.json')
    cases={}
    readers=[]
    for i in range(COUNT):
        folder=root/f'group_{i+1}'
        part=read(folder/'COMPLETED.json')
        expected=read(folder/'REVIEW_TEMPLATE.json')
        ids=[c['case'] for c in part['cases']]
        if part['packet_digest']!=form['packet_digest'] or sorted(ids)!=sorted(c['case'] for c in expected['cases']):
            raise ValueError('Incorrect subset or changed packet identity')
        if set(cases).intersection(ids) or len(ids)!=len(set(ids)):
            raise ValueError('Repeated reader case')
        readers.append(part['reviewer'])
        cases.update((c['case'],c) for c in part['cases'])
    if set(cases)!={c['case'] for c in form['cases']}:
        raise ValueError('Incomplete reader roster')
    reviewer={'identity': 'Three masked Codex model readers, disjoint task assignments',
              'independent':False,'prior_exposure':'One masked model reading per task. No human review or inter-reader agreement. Individual disclosures are retained in the private reader register.'}
    write_fixed(root/'READERS.json',readers)
    write_fixed(root/'COMPLETED.json',{**form,'reviewer':reviewer,'cases':[cases[c['case']] for c in form['cases']]})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('partition','combine'))
    opts=parser.parse_args()
    (partition if opts.action=='partition' else combine)(READER)
