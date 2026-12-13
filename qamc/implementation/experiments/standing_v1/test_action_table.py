"""Synthetic checks of the summary layout before loading any observations."""
import unittest

import action_table as a


def subset():
    return dict(n=3, usable_selection=3, applicable_kept=2, applicable=3, unrelated_kept=1,
                unrelated=4,exact_selection=1,exact=2)


class Display(unittest.TestCase):
    def test_rates(self):
        self.assertEqual(a.rate(1,16),'6.3')
        self.assertEqual(a.rate(2,3),'66.7')

    def test_leaders_and_ties(self):
        fake = {k:subset() for k in a.ARMS}
        fake['full']['unrelated_kept'] = 4
        fake['prior']['exact'] = 3
        result = dict(n=3,methods=fake)
        rows=list(a.cells(result))
        self.assertEqual(len(rows),6)
        self.assertEqual(rows[2].count(r'\best{'),4)
        self.assertEqual(rows[1].count(r'\best{'),2)
        self.assertIn(r'\rowcolor{ours}Compiled',rows[5])
        self.assertIn(' & 100.0 & ',rows[1])
        self.assertIn(r'\best{66.7}',rows[0])
        fake['prior']['usable_selection']=2
        with self.assertRaises(ValueError):
            list(a.cells(result))


if __name__ == "__main__":
    unittest.main()
