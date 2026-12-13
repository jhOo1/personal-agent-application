"""Scorer tests without a model. All examples are artificial."""
import unittest

from estimate import comparison, arm_stats
from extract_actions import item, triples, parsed
from standing_data import ARMS
from test_standing import fixture


def example():
    return dict(action="KEEP",plan=True,specialist=False,
                visible={k:([1] if k!="empty" else []) for k in ARMS},
                writers={a:a for a in ARMS},
                drafts={a:['GetHotels(price="90")'] for a in ARMS})


def pair(w,l,unresolved=0):
    records=[]
    for i in range(w+l+unresolved):
        records.append({'gold_ok':True,'arms':{
            'compiled':dict(request=1,hit=int(i<w),parsed=i<w+l),
            'prior':dict(request=2,hit=int(w<=i<w+l),parsed=True)}})
    return records


class Endpoints(unittest.TestCase):
    def test_missing(self):
        got=comparison(pair(6,2,4),'prior')
        self.assertEqual([33.3333,66.6667],got['unresolved_pp'])
        self.assertEqual(4,got['ties'])
        self.assertAlmostEqual(got['p_exact'],.2890625)

    def test_shared_slots_remain_tied(self):
        tied={'gold_ok':True,'arms':{a:dict(request=0,hit=0,parsed=False) for a in ARMS}}
        self.assertEqual([0,0],comparison([tied]*5,'records')['unresolved_pp'])

    def test_triples(self):
        lines=['GetBus(city="Denver",time="8am")']*2
        self.assertEqual(4,triples(parsed(lines)).total())
        logs=example()
        logs['drafts']['full']=['GetHotels(,city="Denver",)']
        log=item(fixture(1,'Book','a'),logs)
        full=log['arms']['full']
        self.assertTrue(full['parsed'])
        self.assertFalse(full['strict'])
        self.assertEqual((0,1,1),(full['hit'],full['omitted'],full['added']))
        self.assertEqual(1,log['arms']['compiled']['hit'])

    def test_empty_profile_and_unresolved(self):
        row=fixture(1,'Book','a')
        row['applicable_standing_instructions']=[]
        logs=example()
        logs['drafts']['empty']=[]
        observed=item(row,logs)
        for s in ('nlsi','taps'):
            observed['arms']['empty'].update({s+'_error':None,s+'_f1':0,s+'_exact':0})
        result=arm_stats([observed],'empty')
        self.assertEqual(result['exact_selection'],1)
        self.assertIsNone(result['recall'])
        self.assertEqual(result['possible'],1)
        self.assertEqual(result['exact'],0)


if __name__=='__main__':
    unittest.main()
