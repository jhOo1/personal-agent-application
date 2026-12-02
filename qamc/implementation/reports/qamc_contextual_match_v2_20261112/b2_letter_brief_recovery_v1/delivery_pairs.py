"""Prepare blinded pairs for the four previously documented letter problems, without scores."""
import hashlib
import hmac
import json
import os
import secrets
import sys

from recovery_trial import ARMS, PRIVATE, RUN, SETTLED, WRITE, READ, guarded_delivery, original, require, sha

PURPOSES = ('Appeal denied claim.', 'Resolve tax discrepancy.', 'Report safety concern.', 'Document dispute details.')


def build():
    pin = READ(original.PIN)
    units = READ(PRIVATE / (WRITE + '_MANIFEST.json'))['units']
    manifest = {(r['unit']['root_id'],r['unit']['method']):sha(r['request']) for r in units}
    directory = PRIVATE/'masked_delivery_read'
    directory.mkdir(exist_ok=True, mode=0o700)
    key_file = directory/'mask_key'
    if not key_file.exists():
        with key_file.open('xb') as f:
            f.write(secrets.token_bytes(32))
    key = key_file.read_bytes()
    pairs = {}
    for f in (RUN/WRITE/'visible').glob('*/record.json'):
        rec = READ(f)
        u,arm = rec['unit']['root_id'],rec['unit']['method']
        c=pin['cards'][u]
        packet=json.loads(c['dynamic_wire']['messages'][1]['content'])
        query=packet['task']['query']
        if not any('purpose: '+purpose+'\n' in query for purpose in PURPOSES):
            continue
        wire=READ(f.with_name('request.json'))
        require(rec['status']=='OK' and sha(wire)==rec['request_sha256']==manifest[u,arm], 'Bad source writer')
        raw=READ(f.with_name('response.json'))['answer']
        final=guarded_delivery(raw,c['permissions'],c['sources'])
        pair=pairs.setdefault(u, {'task':packet['task'], 'authorized_history':packet['history'], 'letters':{}})
        pair['letters'][arm]=final
    require(len(pairs)==7 and all(set(p['letters'])==set(ARMS) for p in pairs.values()), 'Unexpected problem set')
    material, identities=[],[]
    digest=lambda u:hmac.new(key,u.encode(),hashlib.sha256).digest()
    for i,u in enumerate(sorted(pairs,key=digest),1):
        pair=pairs[u]
        order=ARMS if digest('arm'+u)[0]%2 else ARMS[::-1]
        letters=pair.pop('letters')
        material.append({'example':i,**pair,**{l:letters[a] for l,a in zip(('X','Y'),order)}})
        identities.append({'example':i,'uid':u,'X':order[0],'Y':order[1]})
    for name,data in [('packets',material),('mapping',identities)]:
        file=directory/(name+'.json')
        if not file.exists():
            with file.open('x') as handle:json.dump(data,handle,ensure_ascii=False)
        require(READ(file)==data,'Different masked delivery packet')
    print('Verified seven blinded pairs from four previously documented tasks.')


if __name__=='__main__':
    sys.addaudithook(original.offline)
    os.umask(0o077)
    build()
