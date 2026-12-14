import json
import unittest

import paired_jobs
import perspective_results as review
from qamc import letter_perspective as policy


class LetterPerspective(unittest.TestCase):
    def test_tone_not_enough(self):
        task = dict(query="Write to the school.")
        h = [dict(memory_id="a",text="I prefer a neutral tone."),
             dict(memory_id="b",text="I enjoy cycling.")]
        self.assertIsNone(policy.request(task,"Dear director",h,"local","x"))
        h.append(dict(memory_id="c",text="I prefer a neutral perspective."))
        wire = policy.request(task,"Draft",h,"local","x")
        author = json.loads(wire["messages"][1]["content"])["author_style"]
        self.assertEqual([r["source"] for r in author],["a","c"])
        self.assertEqual(wire["messages"][1],policy.request(task,"Draft",h,"general","x")["messages"][1])
        self.assertNotIn("cycling",str(wire))

    def test_prior_counts(self):
        rows = review.history(review.load("perspective_history"))
        scores = review.totals([r for r in rows if r["profile"]==3],["original"])["original"]
        self.assertEqual((scores["tone"],scores["perspective"],scores["clarity"]),(113,46,117))

    def test_same_scores(self):
        pilot = {r["assignment"] for r in review.load("focus_pilot")["rows"]}
        rows = {key:dict(general=r["original"],local=r["original"]) for key,r
                in review.load("perspective_history").items() if r["draw"]==1 and r["assignment"] in pilot}
        summary = review.report(dict(version=review.LOCK,panel="pilot",rows=rows))
        self.assertEqual(summary["totals"]["original"]["joint"],8)
        self.assertFalse(summary["advance"])
