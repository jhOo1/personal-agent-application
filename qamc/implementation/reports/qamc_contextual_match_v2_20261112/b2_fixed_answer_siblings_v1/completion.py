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


def archived_rp(rows, cards, service):
    run = ROOT / 'admission_rp_reference_v1'
    pin = READ(run/'private/FROZEN.json')
    old.check(pin['service'] == service, 'RP reference service differs')
    actors = old.AUTHOR['original_rows'](rows)
    scores = {}
    for u in rows:
        answer = actors[u]['answer']
        for t in TRACKS:
            wire = {**old.AUTHOR['render'](cards[u]['score_frames'][t], answer), 'model':'qwen3.8-flash'}
            old.check(wire == pin['jobs'][u][t], 'RP release answer or rubric differs')
            # The original dispatcher coalesced identical grading requests across enrolled rows.
            with old.sqlite3.connect((run/t/'samples.sqlite').as_uri()+'?mode=ro',uri=True) as conn:
                keys=conn.execute('select unit_key from samples where request_sha=?',(sha(wire),)).fetchall()
            old.check(len(keys)==1, 'Expected one physical RP reference per exact grading wire')
            path=run/t/'visible'/keys[0][0]/'record.json'
            scores[u,'RPR_PAPER_FULL',t] = old.grade(path,cards[u],answer,t,service,cards)
    return scores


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
    # Each row contributes its positions once, even when it appears in several pairs.
    rows = sorted({u for p in pairs for u in p})
    common_rows = [u for u in rows if all(marks.get((u,a,t)) is not None
                                          for a in (ARM,old.Q) for t in TRACKS)]
    out['row_comparison'] = {}
    for stratum in ('all', *sorted({cards[u]['stratum'] for u in common_rows})):
        selected = [u for u in common_rows if stratum == 'all' or cards[u]['stratum'] == stratum]
        out['row_comparison'][stratum] = {
            'rows':len(selected),'groups':len({cards[u]['group'] for u in selected}),
            'positions':sum(cards[u]['positions'] for u in selected),
            'same_answer':sum(answers[u,ARM]==answers[u,old.Q] for u in selected),
            'matched':{t:{a:sum(marks[u,a,t][0] for u in selected)
                          for a in (ARM,old.Q)} for t in TRACKS}}
    # Secondary matched external comparison. Keep the registered two-method denominator above.
    marks.update(archived_rp(rows,cards,pin['service']))
    methods=(old.Q,ARM,'RPR_PAPER_FULL')
    agreed=[p for p in pairs if all(marks.get((u,a,t)) is not None for u in p for a in methods for t in TRACKS)]
    def external_summary(ps):
        us={u for p in ps for u in p}
        return {'pairs':len(ps),'rows':len(us),'positions':sum(cards[u]['positions'] for u in us),
                'groups':len({cards[u]['group'] for u in us}),
                'joint':{a:sum(all(marks[u,a,t][0]==cards[u]['positions'] for u in p for t in TRACKS)
                               for p in ps) for a in methods},
                'position_match':{t:{a:sum(marks[u,a,t][0] for u in us) for a in methods} for t in TRACKS}}
    out['external_paired']=external_summary(agreed)
    # Publish anonymous sufficient counts so a reader can recompute sensitivity to repeated sources.
    grouped = {}
    for pair in agreed:
        grouped.setdefault(cards[pair[0]]['group'], []).append(pair)
    out['external_joint_per_source'] = sorted(
        [{'pairs':len(ps),'joint':external_summary(ps)['joint']} for ps in grouped.values()],
        key=lambda record:(record['pairs'],*(record['joint'][m] for m in methods)))

    # Choose contrasting examples only after measurement, with a fixed order within each outcome.
    cases = {}
    for p in sorted(agreed,key=lambda pair:sha(['fixed-answer-case',*pair])):
        def perfect(a):
            return all(marks[u,a,t][0]==cards[u]['positions'] for u in p for t in TRACKS)
        if perfect(ARM)==perfect(old.Q):
            continue
        category=('fixed' if perfect(ARM) else 'adaptive')+'_'+cards[p[1]]['stratum']
        if category not in cases:
            cases[category]={'query':cards[p[1]]['task']['query'],'stratum':cards[p[1]]['stratum'],
                             'fixed':answers[p[1],ARM],'adaptive':answers[p[1],old.Q],
                             'sources':cards[p[1]]['sources'],
                             'scores':{t:{a:[marks[u,a,t] for u in p] for a in methods} for t in TRACKS}}
    ext.PROBE.freeze(PRIVATE/'ILLUSTRATIONS.json',json.loads(json.dumps(cases)))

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
