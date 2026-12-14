"""Check coverage and aggregate with the original three-round publication scorer."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import csv
import json
import sys
from full import read, fill, METHODS, FIELDS, SCORER, REPORT, EXPECTED


def settle(out):
    registration=read(out/'registration.json')
    assert registration['source']==EXPECTED and registration['model']==fill.ACTIVE
    assert registration['methods']==list(METHODS) and registration['rounds']==3
    roster=registration['rows']
    assert len(roster)==390 and len(set((x['question'],x['profile']) for x in roster))==390
    assert len({x['uid'] for x in roster})==390
    assert len({x['question'] for x in roster})==39 and len({x['profile'] for x in roster})==10
    rows=[]
    for i,record in enumerate(roster):
        assert i==record['index']
        draws=[]
        for draw in range(1,4):
            scores={}
            for m in METHODS:
                key=f'{i:03d}-{m}-{draw}.json'
                row=read(out/'scores'/key)
                reply=read(out/'answers'/key)
                assert all(row[k]==reply[k]==v for k,v in record.items())
                assert row['answer_sha256']==reply['answer_sha256']==fill.sha(reply['answer'])
                assert row['method']==reply['method']==m and row['draw']==reply['draw']==draw
                assert set(row['fields'])==set(FIELDS)
                assert all(stage in {x[0] for x in row['trace']} for stage in FIELDS)
                scores[m]=row['scores']
            assert len({(v['applicable'],v['inapplicable'],v['nonbold_slots']) for v in scores.values()})==1
            draws.append(dict(scores=scores))
        rows.append(dict(row_index=i,draws=draws))
    assert len(list((out/'scores').glob('*.json')))==3510
    aggregate=run_path(str(REPORT/'benchpres_release_complement_v1/settle.py'))['summarize']
    metrics=aggregate(rows)
    assert all(x['paired']==x['assigned']==390 for x in metrics['rounds'])
    values={}
    for m in METHODS:
        counts=Counter()
        for r in rows:
            for draw in r['draws']: counts.update(draw['scores'][m])
        assert counts['applicable']+counts['inapplicable']==5850
        check={'AAR':100*counts['AAR']/counts['applicable'],
               'MR':100*counts['MR']/counts['inapplicable'],
               'Completeness':counts['complete']/1170,'Joint':100*counts['joint']/1170,
               'Non-bold':100*counts['nonbold']/counts['nonbold_slots']}
        check['Gap']=check['AAR']-check['MR']
        assert all(abs(v-metrics['means'][m][k])<1e-8 for k,v in check.items())
        values[m]=dict(counts=dict(counts),metrics=check)
    fill.save(out/'outcomes.json',rows)
    fill.save(out/'summary.json',dict(model=fill.ACTIVE,assigned=3510,valid=3510,by_round=metrics,methods=values))
    keylist=['AAR','MR','Gap','Non-bold','Completeness','Joint']
    with (out/'summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        table=csv.writer(f)
        table.writerow(['Method','Graded',*keylist,'Joint passes'])
        for m in METHODS:
            table.writerow([m,1170,*[f"{values[m]['metrics'][k]:.2f}" for k in keylist],values[m]['counts']['joint']])
    print((out/'summary.csv').read_text(encoding='utf-8-sig'))
    fill.save(out/'verified.json',dict(assignments=3510,paired=1170,checks='passed',sha256=fill.sha(rows)))

if __name__=='__main__':
    settle(Path(sys.argv[1])/'receipts')
