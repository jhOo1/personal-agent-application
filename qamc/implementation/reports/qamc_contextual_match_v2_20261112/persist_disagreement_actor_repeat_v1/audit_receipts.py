"""Check contemporaneous and historical Actor identity without issuing requests."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2]/'runs'/HERE.parent.name
NEW = RUN/HERE.name
OLD = RUN/'persist_breadth_live_competition_v1'


def read(path):
    return json.loads(path.read_bytes())


def stages(directory):
    idx={}
    for meta_file in directory.glob('visible/*/record.json'):
        item=read(meta_file)
        digest=item['request_sha256']
        wire=read(meta_file.parent/'request.json')
        canonical=json.dumps(wire,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        assert sha256(canonical).hexdigest()==digest and digest not in idx
        idx[digest]=meta_file.parent,item,wire
    return idx


def main():
    counts=Counter()
    original=[]
    fresh=[]
    for d in (1,2,3):
        old=stages(OLD/f'D{d}Actor')
        new=stages(NEW/f'Actor{d}')
        for h,(p,m,w) in new.items():
            q,k,v=old[h]
            assert p!=q and w==v and m['reference_config_sha256']==k['reference_config_sha256']
            assert k['started_unix']<m['started_unix'] and m['automatic_retries']==0
            assert w['max_tokens']==8192
            original.append(k['started_unix'])
            fresh.append(m['started_unix'])
            counts['exact_matched_Actor_wires']+=1
            if m['status']=='OK' and k['status']=='OK':
                counts['valid_answer_pairs']+=1
                before,after=(read(folder/'response.json')['answer'] for folder in (q,p))
                counts['different_answer_bytes']+=before!=after
            else:
                counts['without_two_valid_answers']+=1
    assert max(original)<min(fresh)
    assert counts['exact_matched_Actor_wires']==22
    return counts


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,indent=2))
