import unittest

import omission_probe as probe
import omission_results as om


class OmissionTest(unittest.TestCase):
    def test_span_validation(self):
        valid = '{"request":"menu", "record":"simple", "decision":"avoid complex recipes"}'
        self.assertTrue(probe.check(valid, "plan a menu", "simple recipes"))
        self.assertFalse(probe.check("{}", "q", "r"))
        for invalid in ("[]", "null", '{"role":"support"}', valid.replace("simple","spicy"),
                        valid.replace("menu","takeout"), valid.replace("avoid complex recipes"," ")):
            with self.assertRaises(ValueError):
                probe.check(invalid, "menu", "simple")

    def test_allocation(self):
        gain = dict(x=-1,y=0,z=1)
        self.assertEqual(om.allocation(gain, {"x"}, 2)["net"], -.5)
        self.assertEqual(om.allocation(gain, {"x","z"}, 1)["net"], 0)
        self.assertEqual(om.allocation(gain, set(), 3)["central95"], [0,0])

    def test_generated_outcomes_by_role(self):
        data = om.load("omission")
        repair = om.load("omission_repair")
        out = om.report(data, repair)
        self.assertEqual(out, om.load("omission_stats"))
        self.assertEqual(out["policies"]["quoted"]["correct"], 201)
        rule = out["policies"]["order"]
        self.assertEqual([rule[k] for k in ("reads","writes","correct")], [20,15,204])
        self.assertEqual([rule["roles"][k]["correct"] for k in ("ignore","supportive","dominant")],
                         [79,69,56])
        self.assertEqual(out["policies"]["broad"]["quota20"]["net"], round(6*20/108,5))
        self.assertEqual(out["policies"]["broad"]["roles"]["dominant"]["gains"], 11)
        self.assertEqual(out["policies"]["broad"]["roles"]["ignore"]["losses"], 11)
        repair["recovered"].append(repair["recovered"][0])
        with self.assertRaises(ValueError):
            om.report(data, repair)
        data["rows"].popitem()
        with self.assertRaises(ValueError):
            om.report(data)
