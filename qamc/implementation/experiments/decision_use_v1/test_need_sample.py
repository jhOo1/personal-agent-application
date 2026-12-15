"""Set RPEVAL_ARCHIVE to the pinned ZIP to include the source-pool regression test."""
from collections import Counter
import os
import unittest
from unittest.mock import patch

import need_sample as s


def row(query, *texts):
    return dict(question=query, ignore=list(texts), supportive=[], dominant=[])


class NeedSampleTest(unittest.TestCase):
    def test_label_and_index_do_not_control_choice_or_key(self):
        q = "推荐今天的午餐"
        texts = ["tea", "coffee", "water"]
        a, _ = s.draw([row(q, *texts)], [], [], 1)
        other = dict(row(q), supportive=texts[1:], dominant=texts[:1])
        b, _ = s.draw([other], [], [], 1)
        self.assertEqual(a.keys(), b.keys())
        chosen = min(texts, key=lambda t: s.roster.digest(["need-confirm-1", "record", 0, t]))
        key, = a
        self.assertEqual(a[key], (0, "ignore", q, chosen))
        self.assertEqual(b[key], (0, "dominant" if chosen == "tea" else "supportive", q, chosen))

    def test_formal_and_all_prior_candidates(self):
        formal = [dict(question="请推荐一种晚餐", persona="apple", implicit_persona=["banana"])]
        old = dict(row("推荐今天的午餐", "rain"), supportive=["snow"], dominant=["wind"])
        pool = [old, row(formal[0]["question"], "extra"),
                row("请推荐一款饮料", "APPLE!", "banana", "rain", "snow", "wind", "...")]
        self.assertEqual(s.draw(pool, formal, [0], None), ({}, []))

    def test_dynamic_both_directions(self):
        a, b = "xxxxtide", "xxxxdiet"
        self.assertFalse(s.roster.near(a, b))
        self.assertTrue(s.roster.near(b, a))
        for x, y in [(a, b), (b, a)]:
            for pool in ([row("推荐今天的午餐", x), row("请推荐一款饮料", y)],
                         [row("推荐" + x, "apple"), row("推荐" + y, "pear")]):
                cases, ids = s.draw(pool, [], [], None)
                self.assertEqual(len(cases), 1)
                self.assertEqual(ids[0][0], min(range(2), key=lambda i: s.rank("question", i)))

    def test_dispatch_and_protected_scope(self):
        pool = [row("写一封信", "pear"), row("推荐一家餐厅", "茶", "必须吃素")]
        cases, ids = s.draw(pool, [], [], 1)
        self.assertEqual(ids, [(1, "ignore", 1)])
        self.assertEqual(next(iter(cases.values()))[-1], "必须吃素")
        with patch.object(s, "correspondence", return_value=True):
            self.assertEqual(s.draw(pool, [], [], None), ({}, []))
        with patch.object(s, "route", return_value="reusable"):
            self.assertEqual(s.draw(pool, [], [], None), ({}, []))

    def test_reject_invalid_size_and_changed_source(self):
        for n in (0, -1, True, 1.2):
            with self.assertRaises(ValueError):
                s.sample(None, n)
        with self.assertRaisesRegex(ValueError, "only 0 eligible"):
            s.draw([], [], [], 1)
        with patch.object(s.roster, "load", return_value=([], [])):
            with self.assertRaisesRegex(ValueError, "release"):
                s.sample(None)

    @unittest.skipUnless(os.environ.get("RPEVAL_ARCHIVE"), "Set RPEVAL_ARCHIVE for pinned data")
    def test_pinned_release_and_nested_prefix(self):
        archive = os.environ["RPEVAL_ARCHIVE"]
        cases, ids = s.sample(archive, None)
        self.assertEqual(len(cases), 364)
        self.assertEqual(s.rank(ids), "5cd66369ab821d8543bbe07e939772a9a0b361e9e7c79ce91e05e15e72d7b366")
        expected = {k: v for k, v in cases.items() if v[0] < 120}
        self.assertEqual(s.sample(archive), (expected, ids[:120]))
        self.assertEqual(s.rank(ids[:120]), "d83f1a531846fce7583d53d4a6a074d62653f20ed49e8331b3bccf5c51bdbaab")
        self.assertEqual(Counter(r for _, r, _ in ids[:120]), dict(ignore=60, supportive=55, dominant=5))


if __name__ == "__main__":
    unittest.main()
