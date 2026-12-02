"""Reconstruct scorer requests from terminal writers, and verify registered scorer manifests."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

from closure_comparators import offline
from wide_development import READ, sha

HERE = Path(__file__).resolve().parent


class GradeBindings:
    def __init__(self, driver, pin):
        self.driver = driver
        self.pin = pin
        self.writer_session = driver['Draws'](pin, live=False)
        self.origins = self.writer_session.origins
        self.ledger = self.writer_session.ledger
        self.stats = self.writer_session.stats
        self.checks = {}

    def stage(self, stage, jobs, score=False):
        if not score:
            if stage not in (self.driver['PREP'], self.driver['WRITE']):
                raise ValueError('Unexpected non-scoring request')
            return self.writer_session.stage(stage,jobs)
        digest = sha(self.pin)
        physical = {}
        for key, request in jobs.items():
            if request['model'] != self.pin['model'] or key[0] not in self.pin['cards']:
                raise ValueError('Unexpected scorer request')
            physical.setdefault(sha(request),(key,request))
        if len(physical)>self.pin['limits'][stage]:
            raise ValueError('Unexpected scoring budget')
        registered = self.driver['PRIVATE']/(stage+'_MANIFEST.json')
        checked = False
        if registered.exists():
            manifest = READ(registered)
            protocol = manifest['protocol']
            if protocol['registration']!=digest or protocol['model']!=self.pin['model']:
                raise ValueError('Different registered grading protocol')
            observed = {}
            for item in manifest['units']:
                unit, request = item['unit'], item['request']
                key = unit['root_id'], unit['method']
                digest = sha(request)
                if (unit['stage']!=stage or unit['protocol_sha256']!=sha(protocol)
                        or digest in observed or physical.get(digest)!=(key,request)):
                    raise ValueError('Scoring request does not correspond to the expected delivered answer')
                observed[digest] = key
            if observed.keys()!=physical.keys():
                raise ValueError('Missing or additional physical scoring request')
            checked = True
        self.checks[stage] = {'logical_slots':len(jobs),'unique_physical_requests':len(physical),
                              'same_request_reuse':len(jobs)-len(physical),
                              'registered_manifest_matches':checked}
        # No review of native ratings. Only make the pure request construction traverse every scope.
        return {key:{'status':'AUDIT_ONLY','answer':None,'request_sha256':sha(request)}
                for key,request in jobs.items()}


def main():
    sys.addaudithook(offline)
    driver=run_path(str(HERE/'trial.py'))
    pin=READ(driver['PIN'])
    if sha(pin)!=READ(driver['REG'])['freeze']:
        raise ValueError('Wrong frozen trial')
    if not (driver['PRIVATE']/'DetailedJudge_MANIFEST.json').is_file():
        print(json.dumps({'status':'waiting_for_terminal_writer_stage'}))
        return
    capture=GradeBindings(driver,pin)
    delivered=driver['execute'](pin,capture)
    if len(delivered['rows'])!=432:
        raise ValueError('Missing logical writer slot')
    status=Counter()
    for row in delivered['rows']:
        if row['actor_status']=='OK' and sha(row['answer'])!=row['answer_sha256']:
            raise ValueError('Renderer does not reproduce scored answer')
        status[row['benchmark']+'/'+row['method']+'/'+row['actor_status']]+=1
    print(json.dumps({'study':sha(pin),'writer_status':status,'scorers':capture.checks,
                      'new_cloud_requests_for_audit':0},sort_keys=True,indent=2))


if __name__=='__main__':
    main()
