"""Count valid model responses, not scoreable answers or benchmark wins."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path[:0]=[str(Path(__file__).resolve().parent.parent/'profile_switch_v1'),
              str(Path(__file__).resolve().parents[2]/'src')]
from pace import summary


def audit(logs):
    out={}
    for name in dict.fromkeys(x['stage'] for x in logs):
        batch=[x for x in logs if x['stage']==name]
        q=summary(batch)
        ok=sorted(x['start']+x['elapsed'] for x in batch if x['ok'])
        end=max(x['start']+x['elapsed'] for x in batch)
        span=end-min(x['start'] for x in batch)
        q['success_per_minute']=round(len(ok)*60/span,2)
        q['status']=dict(Counter(str(x['status']) for x in batch))
        q['best_five_minute_rate']=max((sum(t-300<x<=t for x in ok)/5 for t in ok),default=0) if span>=300 else None
        q['response_tokens_total']=sum(x.get('tokens') or 0 for x in batch)
        out[name]=q
    return out


if __name__=='__main__':
    root=Path(sys.argv[1])
    out={}
    for trial in ('completion','cross_test','tie-test'):
        fn=root/trial/'timings.jsonl'
        if not fn.is_file():continue
        logs=[json.loads(line) for line in fn.read_bytes().splitlines()]
        out[trial]=audit(logs)
        peak=[]
        starts=[]
        for key in (1,2,3):
            group=sorted((r for r in logs if r['slot']==key),key=lambda r:r['start'])
            peak.append(max([sum(d['start']<=r['start']<d['start']+d['elapsed'] for d in group)
                             for r in group] or [0]))
            starts.append(max([sum(r['start']-60<d['start']<=r['start'] for d in group) for r in group] or [0]))
        print(trial,'in-flight peaks',peak,'per-minute peaks',starts)
        if trial!='completion':
            assert max(peak)<=15 and max(starts)<=20
    print(json.dumps(out,indent=1))
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(json.dumps(out,indent=1)+'\n',encoding='utf8',newline='\n')
