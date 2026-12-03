"""Complete missing development grades for the first archived query-only Figure 17 answer."""
from collections import Counter
import json
import sys
from runpy import run_path
import compare as old
from matched_controls import compare_controls
from wide_development import READ, ROOT, ext, sha

RUN = ROOT / (old.HERE.name + '_grade_completion')
PRIVATE = RUN / 'private'
PIN = PRIVATE / 'FROZEN.json'
REG = old.HERE / 'COMPLETION_REGISTRATION.json'
RESULTS = old.HERE / 'COMPLETION_RESULTS.json'
ARM = 'FIGURE17_EMPTY'
TRACKS = old.TRACKS


def capture(pairs, cards, answers, wires, marks, jobs, paths, service):
    rows = sorted({u for pair in pairs for u in pair})
    old.check(len(rows) == 140 and len(pairs) == 114, 'Unexpected development cohort')
    # A request that already has a physical receipt stays terminal even when its grade failed to parse.
    fresh = {t:{} for t in TRACKS}
    aliases = []
    for t in TRACKS:
        for u in rows:
            key = u, ARM, t
            if key in paths:
                continue
            wire = jobs[key]
            h = sha(wire)
            old.check(wire['model'] == 'qwen3.8-flash', 'Changed judge identity')
            entry = fresh[t].setdefault(h, [u, wire])
            old.check(entry[1] == wire, 'Wire mismatch')
            aliases.append([u, t, entry[0], h])
    frozen = {'jobs':fresh,'aliases':aliases,'limits':{t:len(fresh[t]) for t in TRACKS},
              'service':service,'cohort':sha(pairs),'writers':sha([[u,sha(answers[u,ARM])] for u in rows]),
              'old_grades':sha([[u,t,marks.get((u,ARM,t))] for u in rows for t in TRACKS]),
              'policy':old.Q}
    return frozen, (pairs,cards,answers,wires,marks,jobs)


def registration(frozen):
    return {'freeze':sha(frozen),'limits':frozen['limits'],'allocated_pairs':114,'development_rows':140,
            'actor_calls':0,'rule':'Complete every never-dispatched grade of the archived first empty Figure 17 answer, both templates. Preserve all prior grades and failures. No early stopping.'}


def settle(pin, data):
    pairs,cards,answers,wires,marks,jobs = data
    tally = Counter()
    used = set()
    tokens = []
    for uid,t,donor,h in pin['aliases']:
        path = old.stage_file(RUN,t,donor,ARM,h)
        marks[uid,ARM,t] = old.grade(path,cards[uid],answers[uid,ARM],t,pin['service'],cards)
        if path not in used:
            rec = READ(path)
            tally[rec['status']] += 1
            tokens.append((rec.get('usage') or {}).get('total_tokens'))
            used.add(path)
    old.check(len(used)==sum(pin['limits'].values()), 'Incomplete or duplicate physical ledger')
    out = compare_controls(pairs,cards,answers,wires,marks,jobs,TRACKS,old.Q)
    out['figure17_vs_qamc'] = old.summarize(pairs,pairs,ARM,marks,cards)
    out.update(new_model_calls=len(used),status=dict(tally),reported_tokens=sum(x for x in tokens if x is not None),
               unknown_usage=tokens.count(None),freeze=sha(pin))
    ext.PROBE.freeze(RESULTS,out)


def main():
    action, = sys.argv[1:]
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        if action in ('freeze','settle'):
            frozen,data = old.main(completion=capture)
            if action == 'freeze':
                ext.PROBE.freeze(PIN,frozen)
                ext.PROBE.freeze(REG,registration(frozen))
            else:
                old.check(READ(PIN)==frozen and READ(REG)==registration(frozen), 'Pinned development inputs changed')
                settle(frozen,data)
            print(READ(REG))
            return
        old.check(action == 'run','Unknown command')
        pin=READ(PIN)
        old.check(READ(REG)==registration(pin) and ext.PROBE.read_reference()[1]==pin['service'],
                  'Wrong registration or service')
        study=run_path(str(old.PARENT/'scoped_constructive_planning_v1/study.py'))
        cls=study['Dispatch']
        cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
        runner=cls(pin)
        for t in TRACKS:
            jobs={(u,ARM):wire for u,wire in pin['jobs'][t].values()}
            runner.stage(t,jobs,score=False)  # Already deduplicated and archive-checked in capture.
        print(json.dumps(runner.stats))

if __name__=='__main__':
    main()
