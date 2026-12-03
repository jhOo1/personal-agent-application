"""Synthetic failure tests and exact-wire replay on earlier development-only fixtures."""
import json
from collections import Counter, defaultdict
from functools import lru_cache
import unittest
from unittest.mock import patch

import opponent_archive as archive
import opponents as opp


class OpponentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This is the 216 development-only experiment, never the mixed panel/phase file.
        frozen = archive.read(archive.RUNS/'b2_direct_packet_v1/private/FROZEN.json')
        assert len(frozen['cards']) == 216
        cls.service = frozen['service']
        cls.cards = list(frozen['cards'].values())

    def one(self, domain):
        return next(c for c in self.cards if c['domain'] == domain)

    def test_input_failure_precedes_dispatch(self):
        c = self.one('RPEval')
        changed = dict(c, task=dict(c['task'], query='Synthetic different task'))
        for method in ('RPR_PAPER_FULL','DIET_COUNT'):
            got = opp.generate(changed, method, lambda *_: self.fail('Must not send a request'))
            self.assertEqual(got, dict(status='PUBLIC_INPUT_BINDING_MISMATCH', answer=None))

    def test_transport_errors_and_wrong_receipts(self):
        for method, domain in opp.DOMAINS.items():
            c = self.one(domain)
            bad = lambda s,w: dict(status='PENDING_DELIVERY_UNKNOWN',answer=None,request_sha256=opp.sha(w))
            self.assertEqual(opp.generate(c,method,bad), dict(status='PENDING_DELIVERY_UNKNOWN', answer=None))
            with self.assertRaises(RuntimeError):
                opp.generate(c,method,lambda s,w:dict(status='OK',answer='hi',request_sha256='wrong'))

    def test_bench_matched_receipts(self):
        c = self.one('BenchPreS')
        for method in ('PAPER_SELECTIVITY','STRONG_GATE'):
            real = 'GEPA_SELECTED_BOUNDS' if method == 'STRONG_GATE' else method
            projected = (opp.BENCH if method == 'STRONG_GATE' else opp.BASE/'benchpres_matched_paper_v1')/'RESULT_ROWS.json'
            rows = archive.field(projected, """select json_extract(value,'$.selector_request'),
                json_extract(value,'$.selector_answer'),json_extract(value,'$.actor_request_sha256'),json_extract(value,'$.answer')
                from json_each(?) where json_extract(value,'$.uid')=? and json_extract(value,'$.method')=?""", c['uid'],real)
            self.assertEqual(len(rows),1)
            initial,selection,actor_hash,answer = rows[0]
            stages = []
            def replay(stage,w):
                stages.append(stage)
                if stage == 'Selector':
                    self.assertEqual(w,json.loads(initial))
                    text = selection
                else:
                    self.assertEqual(opp.sha(w),actor_hash)
                    text = answer
                return dict(status='OK',answer=text,request_sha256=opp.sha(w))
            self.assertEqual(opp.generate(c,method,replay),dict(status='OK', answer=answer))
            self.assertEqual(stages, ['Actor'] if method == 'PAPER_SELECTIVITY' else ['Selector','Actor'])

    def test_persist_historical_chains_and_service_separation(self):
        c = self.one('PersistBench')
        old = archive.read(archive.RUNS/'persist_exposure_fr3_v1/EXECUTION.json')['service_reference_sha256']
        for method in ('PB_RUBRIC','SELECTED_GEPA','SELF_RECHECK'):
            stages = []
            def replay(stage,w):
                path = archive.first_receipt(c,method,stage,w,old)
                self.assertIsNotNone(path)
                self.assertIsNone(archive.first_receipt(c,method,stage,w,self.service))
                stages.append(stage)
                return dict(request_sha256=opp.sha(w),status='OK',answer=archive.read(path.with_name('response.json'))['answer'])
            result = opp.generate(c,method,replay)
            self.assertEqual(result['status'],'OK')
            self.assertEqual(stages, {'PB_RUBRIC':['Actor'], 'SELECTED_GEPA':['Route','Select','Actor'],
                                      'SELF_RECHECK':['Select','Actor']}[method])

    def test_complete_development_rp_and_diet_request_replay(self):
        # Explicitly project only the 151 development roots. Five lack original reader text.
        cards = {c['uid']: c for c in self.cards if c['domain'] == 'RPEval'}
        ids = json.dumps(list(cards))
        self.assertEqual(len(cards),151)
        registered = archive.field(opp.RPE/'RESULT_ROWS.json', """select json_extract(value,'$.uid'),
            json_extract(value,'$.reader_requests'),json_extract(value,'$.reader_responses'),
            json_extract(value,'$.actor_request'),json_extract(value,'$.answer')
            from json_each(?) where json_extract(value,'$.uid') in (select value from json_each(?))
            and json_extract(value,'$.method')='RPR_PAPER_FULL' and json_extract(value,'$.actor_status')='OK'
            and json_extract(value,'$.reader_responses.RPR_MLE') is not null
            and json_extract(value,'$.reader_responses.RPR_IPE') is not null""",ids)
        self.assertEqual(len(registered),146)
        terminals = {}
        for owner, index, slot, label in (
                ('figure17_memgate_wide_v1', '$.cards', '$.wires.NATIVE', 'NATIVE'),
                ('admitted_writer_factor_v1', '$.jobs', '$.COMPACT', 'COMPACT'),
                ('diet_habit_action_expert_v1', '$.jobs', '$.COUNT', 'COUNT')):
            rows = archive.field(archive.RUNS/owner/'private/FROZEN.json',
                'select key,value from json_each(?,?) where key in (select value from json_each(?))',index,ids)
            for uid, data in rows:
                wire = json.loads(data)
                for key in slot.split('.')[1:]:
                    wire = wire[key]
                terminals[uid] = label,wire

        @lru_cache(None)
        def control_paths(directory, stage):
            result = defaultdict(set)
            inherited = directory/'private'/(stage+'_ARCHIVE.json')
            if inherited.is_file():
                for _,_,r in archive.read(inherited):
                    path = (opp.ROOT/r['archive']).parent/'visible'/r['archive_unit']/'record.json'
                    result[r['request_sha256']].add(path)
            for path in (directory/stage/'visible').glob('*/record.json'):
                result[archive.read(path)['request_sha256']].add(path)
            return result

        totals = Counter()
        for uid, requests, responses, actor, answer in registered:
            c = cards[uid]
            wires, replies = json.loads(requests), json.loads(responses)
            wires['Actor'], replies['Actor'] = json.loads(actor),answer

            def replay(stage,wire):
                if stage in wires:
                    self.assertEqual(wire,wires[stage])
                    return dict(status='OK',answer=replies[stage],request_sha256=opp.sha(wire))
                if stage == 'Writer':
                    label, original = terminals[uid]
                    self.assertEqual(wire,original)
                    totals[label] += 1
                    return dict(status='OK',answer='Verified request',request_sha256=opp.sha(wire))
                if stage == 'PacketPreparation':
                    source = opp.ROOT/c['baseline_replay']['receipt']
                else:
                    directory = (opp.ROOT/c['controls_origin']).parents[1]
                    tag = stage
                    if directory.name == 'generalist_compute_control_v1':
                        directory = archive.RUNS/'shared_task_expert_v1'
                        tag = {'ExtensionPlan':'SharedPlan','ExtensionRoute':'MemoryRoute'}[stage]
                    sources = control_paths(directory,tag)[opp.sha(wire)]
                    self.assertEqual(len(sources),1)
                    source, = sources
                record = archive.read(source)
                self.assertEqual(archive.read(source.with_name('request.json')),wire)
                self.assertEqual(record['request_sha256'],opp.sha(wire))
                text = archive.read(source.with_name('response.json'))['answer'] if record['status']=='OK' else None
                return dict(status=record['status'],answer=text,request_sha256=opp.sha(wire))

            self.assertEqual(opp.generate(c,'RPR_PAPER_FULL',replay),dict(status='OK',answer=answer))
            self.assertEqual(opp.generate(c,'DIET_COUNT',replay),dict(status='OK',answer='Verified request'))
        self.assertEqual(totals,dict(COMPACT=57,COUNT=9,NATIVE=80))

    def test_memadapter_logical_and_physical_first(self):
        c = self.one('RPEval')
        stages = []
        def replay(stage,wire):
            path = archive.first_receipt(c,'RELEASED_MEMADAPTER',stage,wire,self.service)
            self.assertIsNotNone(path)
            stages.append(stage)
            return dict(request_sha256=opp.sha(wire),status='OK',answer=archive.read(path.with_name('response.json'))['answer'])
        self.assertEqual(opp.generate(c,'RELEASED_MEMADAPTER',replay)['status'],'OK')
        self.assertEqual(stages,list(archive.MEM_STAGES))

    def test_diet_native_and_compact_contracts(self):
        from diet_habit_policy import candidates, count_control, modify
        jobs = archive.read(archive.RUNS/'diet_habit_action_expert_v1/private/FROZEN.json')['jobs']
        c = next(c for c in self.cards if c['uid'] in jobs)
        wires = jobs[c['uid']]
        packet = json.loads(wires['BASE']['messages'][1]['content'])
        p, compact = opp.diet_prompts()
        self.assertEqual(compact, wires['COUNT']['messages'][0]['content'])
        chosen, soft = candidates(packet)
        self.assertTrue(chosen)
        adjusted = modify(packet,'COUNT',count_control(c['task']['query'],soft,len(chosen)))
        self.assertEqual(opp.core.text_request(compact,adjusted),wires['COUNT'])
        rank = lambda order: json.dumps({'rankings':[dict(memory_id=s['memory_id'],order=order) for s in c['sources']]})
        for ordered, visible, expected in [('ABC',False,['RPR_IPE','Writer']),
                 ('CAB',False,['RPR_IPE','ExtensionPlan','ExtensionRoute','RPR_MLE','Writer']),
                 ('CAB',True,['RPR_IPE','ExtensionPlan','ExtensionRoute','Writer'])]:
            stages = []
            def direct(stage, wire):
                stages.append(stage)
                if stage=='Writer':
                    if visible:
                        self.assertEqual(wire,wires['COUNT'])
                    else:
                        self.assertEqual((wire['max_tokens'],wire['messages'][0]['content']), (4096,'You are a helpful assistant'))
                    return 'fixture output'
                return {'RPR_IPE':rank(ordered),'RPR_MLE':rank(ordered),'ExtensionPlan':'{}','ExtensionRoute':'{"active":[]}'}[stage]
            with patch.object(opp.core,'generalist_packet',return_value=(packet if visible else {'history':[]},{})):
                self.assertEqual(opp.diet(c['uid'],c['task'],c['sources'],direct),'fixture output')
            self.assertEqual(stages,expected)


if __name__ == '__main__':
    unittest.main()
