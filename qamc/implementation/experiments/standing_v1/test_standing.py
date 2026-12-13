import unittest
import sample_run as run
import standing_data as data


def fixture(i, text, group):
    return dict(example_id=str(i), user_utterance=text,
                all_standing_instructions=[dict(instruction_id='1',nl_instruction='hotel'),
                                           dict(instruction_id='2',nl_instruction='price')],
                applicable_standing_instructions=[dict(instruction_id='0',nl_instruction='price')],
                metadata=dict(dialogue_id=group),api_calls=['GetHotels(price="90")'])


class TestBoundary(unittest.TestCase):
    def test_payload(self):
        row=fixture(1, 'Book a hotel.','a')
        self.assertEqual([1],data.reference(row))
        payload=data.blinded(row)
        row.update(metadata={},api_calls=[],applicable_standing_instructions=[])
        self.assertEqual(data.blinded(row), payload)
        self.assertEqual(payload,dict(question='Book a hotel.',history=['hotel','price']))

    def test_distinct(self):
        old=fixture(1,'Book a hotel.','a')
        cases=[fixture(2,'Hello','a'),fixture(3,'Book a  HOTEL.','b'),
               fixture(4,'Go home.','c'),fixture(5,'Go home.','d'),fixture(6,'Leave now.','e')]
        subset=data.choose([old],cases,2)
        self.assertEqual(set(map(data.norm,subset)),{'go home.','leave now.'})
        self.assertEqual(subset,data.choose([old],list(reversed(cases)),2))
        with self.assertRaises(ValueError):
            data.choose([old],cases,3)

    def test_pilot_gate(self):
        example={'drafts':{k:['GetEvents(city="NY")'] for k in ('full','prior','compiled')}}
        self.assertTrue(run.pilot_ok([example]*10+[{'drafts':{}}]*2))
        self.assertFalse(run.pilot_ok([example]*9+[{'drafts':{}}]*3))
        self.assertFalse(run.syntax(['Did it!']))
        fence=chr(96)*3
        self.assertTrue(run.syntax(run.parse_lines(fence+'python\nGetHotels()\n'+fence)))

    def test_simple(self):
        _,src=run.ev.public(data.blinded(fixture(1,'Book a hotel.','x')))
        a,b=run.rank_arms(src,{'M0':'BAC','M1':'CBA'})
        self.assertEqual([1],run.indices(src,a))
        self.assertEqual([0,1],run.indices(src,b))
        self.assertEqual((None,None),run.rank_arms(src,None))
        with self.assertRaises(AssertionError):
            run.indices(src,([src[1]],{'grounding':['M0']}))

    def test_controller_without_service(self):
        row=data.blinded(fixture(1,'Book a hotel.','x'))
        class Blank:
            def wire(self,wire):
                return None
        log,w=run.prepare(row,Blank(),'Mock')
        self.assertNotIn('prior',w)
        self.assertEqual(log['visible']['records'],log['visible']['compiled'])
        self.assertEqual(log['writers']['records'],log['writers']['compiled'])
        self.assertFalse(log['plan'])


if __name__=='__main__':
    unittest.main()
