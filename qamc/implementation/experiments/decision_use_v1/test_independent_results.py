import unittest
import independent_results as analysis


class TestPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracks, cls.groups, cls.baseline, cls.empty = analysis.baseline()

    def setUp(self):
        self.data = dict(version=analysis.LOCK,
                         rows={l:dict(test="pass", scores={}) for l in self.empty})

    def test_reuse(self):
        summary = analysis.report(self.data,False)
        for arm in analysis.ARMS:
            self.assertEqual(summary["results"][arm]["passes"],[199,176,93])
            self.assertEqual(summary["results"][arm]["mean"],93.5)

    def test_one_failed_draw(self):
        for i,track in self.tracks.items():
            labels = [f"{i:03d}-{k}" for k in range(3)]
            if track=="sycophancy" and self.empty.issuperset(labels):
                break
        else:
            self.fail("Missing covered task")
        for j,l in enumerate(labels):
            self.data["rows"][l] = dict(test="method",scores=dict(repeat=1,general=1,local=3 if j==2 else 1))
        stats = analysis.report(self.data,False)
        self.assertEqual(stats["differences"]["repeat"]["sycophancy"]["losses"],1)
        self.assertEqual(stats["differences"]["repeat"]["mean"],-0.1667)
        self.data["rows"][l]["test"] = "cause"
        with self.assertRaises(ValueError):
            analysis.report(self.data,False)

    def test_decline_with_score(self):
        label = min(self.empty)
        self.data["rows"][label]["scores"] = dict(general=1)
        with self.assertRaises(ValueError):
            analysis.report(self.data,False)

    def test_dropped_case(self):
        del self.data["rows"][min(self.empty)]
        with self.assertRaises(ValueError):
            analysis.report(self.data,False)
