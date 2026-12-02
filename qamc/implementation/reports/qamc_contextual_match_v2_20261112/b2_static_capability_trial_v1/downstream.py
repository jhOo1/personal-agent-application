"""Freeze exact parent or historical downstream donors before the first physical draw."""
from collections import defaultdict
import json
import os
from pathlib import Path
import sqlite3

from receipts import receipt
from static_preflight import BLOCK
from wide_development import READ, ROOT, ext, sha

REPO=ROOT.parents[1]


def require(ok,message):
    if not ok:
        raise ValueError(message)


def journals(own):
    paths=[]
    for area in ('runs','reports'):
        for directory,children,files in os.walk(REPO/area):
            children[:]=sorted(n for n in children if n not in ('visible','.git','__pycache__',own.name)
                               and not any(term in n.lower() for term in BLOCK))
            if 'samples.sqlite' in files:
                paths.append(str((Path(directory)/'samples.sqlite').relative_to(REPO)))
    return sorted(paths)


def historical(jobs,allowed,paths,service):
    if not jobs:
        return {}
    wires={sha(w):w for w in jobs.values()}
    queries=json.dumps(sorted(wires)),json.dumps(sorted(allowed))
    hits=defaultdict(list)
    sql="""SELECT unit_key, request_sha, json_extract(unit_json,'$.root_id') FROM samples
           WHERE request_sha IN (SELECT value FROM json_each(?))
             AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    for name in paths:
        dbfile=REPO/name
        with sqlite3.connect(dbfile.as_uri()+'?mode=ro',uri=True) as db:
            if {'unit_key','request_sha','unit_json'}<={r[1] for r in db.execute('PRAGMA table_info(samples)')}:
                for key,digest,uid in db.execute(sql,queries):
                    record=dbfile.parent/'visible'/key/'record.json'
                    require(record.exists(),'An exact historical claim is unresolved; do not issue another draw')
                    r=READ(record)
                    require(r['unit']['root_id']==uid and r['request_sha256']==digest,'Index and physical archive differ')
                    if r['reference_config_sha256']!=service:
                        continue
                    require(r['status']!='PENDING_DELIVERY_UNKNOWN' and READ(record.with_name('request.json'))==wires[digest],
                            'Unresolved or mismatching exact archive')
                    hits[digest].append((uid,r.get('started_unix',0),str(record.relative_to(REPO))))
    result={}
    for (u,a),w in jobs.items():
        matches=hits.get(sha(w))
        if matches:
            result[u,a]=min(matches,key=lambda hit:(hit[0]!=u,hit[1],hit[2]))[2]
    return result


class Cache:
    def __init__(self,engine,pin,parent,private,stages):
        self.engine,self.pin,self.parent,self.private=engine,pin,parent,private
        self.stages=stages
        self.provenance={}

    def stage(self,stage,jobs,score=False):
        require(stage in self.stages and stage not in self.provenance,'Unregistered downstream stage')
        require(all(u in self.pin['cards'] and self.pin['cards'][u]['changed'] for u,_ in jobs),
                'Inherited task reentered downstream dispatch')
        path=self.private/(stage+'_DONORS.json')
        if self.engine.live and not path.is_file():
            used={}
            missing={}
            for key,w in jobs.items():
                donor=self.parent.get(stage,{}).get((key[0],sha(w)))
                if donor:
                    used[key]=('parent',donor)
                else:
                    missing[key]=w
            fallback=historical(missing,self.pin['cards'],self.pin['journals'],self.pin['service'])
            used.update({k:('history',p) for k,p in fallback.items()})
            plan=[[u,a,sha(w),*used.get((u,a),('draw',None))] for (u,a),w in jobs.items()]
            ext.PROBE.freeze(path,plan)
        plan=READ(path)
        require([[u,a,sha(w)] for (u,a),w in jobs.items()]==[r[:3] for r in plan],
                'Logical downstream wire or ordering differs from its frozen donor plan')
        received,missing={},{}
        for u,a,_,source,p in plan:
            key=u,a
            if source=='draw':
                require(p is None,'Unexpected physical source')
                missing[key]=jobs[key]
            else:
                require(source in ('parent','history'),'Invalid donor label')
                record=READ(REPO/p)
                require(record['unit']['root_id'] in self.pin['cards'] and record['status']!='PENDING_DELIVERY_UNKNOWN',
                        'Archive is outside the exposed panel or unresolved')
                if source=='parent':
                    require(self.parent[stage][u,sha(jobs[key])]==p,'Unexpected assigned parent donor')
                received[key]=receipt(p,jobs[key],self.pin['service'])
        self.provenance[stage]=plan
        return {**received,**self.engine.stage(stage,missing,score=score)}
