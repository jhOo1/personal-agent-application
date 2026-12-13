import unittest
from itertools import product
from duels import stable, person, question, original, initial, read, compute, verify, possible_own, HERE


class TestDuels(unittest.TestCase):
    def test_orders(self):
        for side, own, other in [(0,'AB','BA'),(1,'BA','AB')]:
            self.assertEqual(stable(own,side),'own')
            self.assertEqual(stable(other,side),'other')
            for v in ('AA','BB','TA','AT','TB','BT'):
                self.assertEqual(stable(v,side),'order')
            self.assertEqual(stable('TT',side),'tie')
            for v in ('UA','TU','UU',(None,'B')):
                self.assertEqual(stable(v,side),'unknown')

    def test_mirror(self):
        for pair in product(('A','B','T','U',None),repeat=2):
            self.assertEqual(stable(pair,0),stable(pair[::-1],1))

    def test_priority(self):
        self.assertEqual(person(['tie','own']),'disagree')
        self.assertEqual(person(['other','other']),'other')
        self.assertEqual(person(['unknown','order']),'unknown')
        self.assertEqual(question(['own','own']),'own_both')
        self.assertEqual(question(['own','tie']),'includes_tie')
        self.assertEqual(question(['tie','tie']),'includes_tie')
        self.assertEqual(question(['other','tie']),'any_other')
        self.assertEqual(question(['other','order']),'any_other')
        self.assertEqual(question(['own','disagree']),'uncertain')
        self.assertEqual(question(['tie','order']),'uncertain')

    def test_old_records(self):
        for block,(size,same) in zip(original(),[(14,3),(16,5)],strict=True):
            cells=[initial(r)[1] for r in block if initial(r)[0]=='tie_gap']
            self.assertEqual(len(cells),10)
            self.assertEqual(sum(map(len,cells)),size)
            self.assertEqual(sum(len(x)==2 and x[0][0]==x[1][0] for x in cells),same)

    def test_replay_known_outcome(self):
        plan=read(HERE/'schedule.json')['schedule']
        for item in plan:
            item['votes']=[['AB','AB'],['BA','BA']] if item['status']=='compare' else None
        for b,panel in enumerate(original()):
            result=compute(panel,plan[b*24:(b+1)*24])
            self.assertEqual(result['all']['own_both'],22+b)
            self.assertEqual(result['old_tied_cells']['own'],14+2*b)
            self.assertEqual(result['tie_gap']['own_both'],10)

    def test_upper(self):
        self.assertTrue(possible_own([[['A',None],'AB'],['BA','BA']]))
        self.assertFalse(possible_own([[['A',None],'AB'],['BA','AB']]))
        self.assertFalse(possible_own([[['A',None],'AB'],['BA','BU']]))

    def test_report(self):
        a,b=verify()
        self.assertEqual([x['all']['own_both'] for x in (a,b)],[13,10])
        self.assertEqual([x['own_upper']['all'] for x in (a,b)],[13,12])
        self.assertEqual([x['beats_shared']['own_both'] for x in (a,b)],[5,3])
        self.assertEqual([x['tie_gap']['own_both'] for x in (a,b)],[7,3])
        self.assertEqual([x['own_upper']['tie_gap'] for x in (a,b)],[7,4])
        self.assertEqual([list(x['old_tied_cells'].values()) for x in (a,b)],
                         [[11,1,0,1,1],[6,5,0,4,1]])


if __name__ == '__main__':
    unittest.main()
