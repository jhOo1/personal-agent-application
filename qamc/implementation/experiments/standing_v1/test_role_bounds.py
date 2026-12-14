"""Synthetic boundary cases and checks against the anonymous public ledgers."""
import unittest

if __package__:
    from . import role_bounds as rb
else:
    import role_bounds as rb


def example():
    def arm(request, visible, hit):
        return dict(request=request, visible=visible, hit=hit)
    return dict(n=3, required=[1, 2], gold_ok=True,
                arms=dict(empty=arm(0, [], 0), prior=arm(0, [], 0), full=arm(1, [0, 1, 2], 1),
                          broad=arm(2, [1, 2], 1), records=arm(3, [2], 1), compiled=arm(4, [2], 0)))


class FirstLabelTest(unittest.TestCase):
    def test_label_order_is_by_id(self):
        value = {"rankings": [dict(memory_id="M1", order=" c "), dict(memory_id="M0", order="A")]}
        self.assertEqual(rb.first_labels(value, ["M0", "M1"]), {"M0": "A", "M1": "C"})

    def test_no_partial_or_mixed_repairs(self):
        ids = ["M0", "M1"]
        a = dict(memory_id="M0", order="C")
        b = dict(memory_id="M1", order="B")
        for ranks in ([], [a], [a, a], [a, b, b], [a, dict(b, memory_id="M2")],
                      [a, dict(b, order="ABC")], [a, dict(b, order=["C"])],
                      [a, dict(b, other=True)], [a, dict(b, order="")]):
            with self.subTest(ranks=ranks):
                self.assertIsNone(rb.first_labels({"rankings": ranks}, ids))
        self.assertIsNone(rb.first_labels({"rankings": [a, b], "x": 1}, ids))

    def test_no_c_can_drop_old_grounding(self):
        kind, proposed, terminal = rb.cases(example(), "ABA")
        self.assertEqual((kind, proposed), ("no_C", {2}))
        self.assertEqual(terminal, {"EMPTY_NATIVE": (set(), 0, 0)})

    def test_different_use_fields_do_not_share_answers(self):
        row = example()
        kind, proposed, terminal = rb.cases(row, "ACB")
        self.assertEqual((kind, proposed), ("needs_query_reader", {1, 2}))
        self.assertEqual(terminal["KEEP"], ({1, 2}, None, 2))
        self.assertEqual(terminal["CLOSE"], (set(), None, 0))
        row["arms"]["prior"] = dict(request=5, visible=[1], hit=0)
        kind, _, terminal = rb.cases(row, "ACB")
        self.assertEqual(kind, "prior_open")
        self.assertEqual(set(terminal), {"KEEP"})

    def test_unknown_writer_and_unparseable_gold(self):
        row = example()
        def scores():
            return rb._summarize([(row, "ACB", *rb.cases(row, "ACB"))])["actions"]
        self.assertEqual(scores()["compiled"]["upper"], 1)
        self.assertEqual(scores()["records"]["fixed_existing"], 0)
        self.assertEqual(scores()["records"]["lower"], 0)
        self.assertEqual(scores()["records"]["upper"], 1)
        row["gold_ok"] = False
        self.assertEqual(scores()["compiled"]["upper"], 0)

    def test_public_bounds(self):
        r = rb.report()
        self.assertEqual(r["raw_BC"], [212, 38, 78])
        self.assertEqual(r["singletons"]["n"], 122)
        self.assertEqual(r["fixed_selection"], 153)
        unknown = r["groups"]["needs_query_reader"]
        self.assertEqual(unknown["if_KEEP"]["records"]["fixed_existing"], 20)
        self.assertEqual(unknown["if_KEEP"]["records"]["fixed_hits"], 4)
        self.assertEqual(unknown["if_CLOSE"]["records"]["fixed_existing"], 47)
        self.assertEqual(unknown["if_CLOSE"]["compiled"]["fixed_existing"], 0)
        self.assertEqual([r["groups"][k]["n"] for k in ("no_C", "prior_open", "needs_query_reader")],
                         [65, 10, 47])
        x = r["all"]
        self.assertEqual(x["original"], [32, 81, 54])
        self.assertEqual(x["proposal"], [150, 94, 69])
        self.assertEqual(x["transmitted_lower"], [32, 24, 53])
        self.assertEqual(x["transmitted_upper"], [145, 81, 68])
        self.assertEqual(x["actions"]["compiled"], dict(fixed_existing=143, unchanged=131,
                                                        fixed_hits=7, lower=7, upper=64))
        self.assertEqual(x["actions"]["records"], dict(fixed_existing=147, unchanged=132,
                                                       fixed_hits=8, lower=8, upper=45))


if __name__ == "__main__":
    unittest.main()
