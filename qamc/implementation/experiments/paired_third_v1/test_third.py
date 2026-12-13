import unittest
import third as t


def fill(x):
    return [dict(**r,votes=[[[x[0],x[1]] for _ in range(2)] for _ in range(2)]
                      if r['status']=='compare' else None) for r in t.schedule()]


class Printed(unittest.TestCase):
    def test_different_order_mapping(self):
        initial=[[['A','B'],['A','B']],[['B','A'],['B','A']]]
        self.assertTrue(t.passes(initial,initial=True))
        self.assertFalse(t.passes(initial))

    def test_best_case(self):
        totals=t.report(fill('AB'))
        self.assertEqual([x['ordinal'] for x in totals],[13,10])
        self.assertEqual([x['upper'] for x in totals],[13,12])
        self.assertEqual([x['both'] for x in totals],[5,3])

    def test_unavailable(self):
        totals=t.report(fill((None,'U')))
        self.assertEqual([x['ordinal'] for x in totals],[1,0])
        self.assertEqual([x['upper'] for x in totals],[13,12])

    def test_ties(self):
        totals=t.report(fill('AT'))
        self.assertEqual([x['upper'] for x in totals],[1,0])

    def test_no_substitution(self):
        data=fill('AB')
        data[2],data[3]=data[3],data[2]
        with self.assertRaises(AssertionError):
            t.report(data)


if __name__ == '__main__':
    unittest.main()
