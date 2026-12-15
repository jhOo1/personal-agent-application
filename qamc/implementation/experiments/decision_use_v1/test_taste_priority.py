from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import taste_priority as rule


def link(k, kind="preference"):
    return dict(kind=kind, source=k, evidence=k, use="rank")


def packet():
    return dict(decisions=[
        dict(anchor="shared choice", evidence=[link(s) for s in "abcd"]),
        dict(anchor="feasibility", evidence=[link("b"), link("d", "constraint")])
    ])


class Priorities(unittest.TestCase):
    def test_bound_roles(self):
        view = packet()
        orders = dict(a="ABC", b="BAC", c="BCA", d="ABC")
        strong = rule.project(view, orders, "priority")
        self.assertEqual(strong["decisions"][0]["evidence"],
                         [dict(link("b"), use=rule.OPTION), link("c"), link("d")])
        self.assertEqual(strong["decisions"][1]["evidence"],
                         [dict(link("b"), use=rule.OPTION), link("d", "constraint")])
        weak = rule.project(view, orders, "first")
        self.assertEqual(weak["decisions"][0]["evidence"], [link(s) for s in "bcd"])
        self.assertEqual(view, packet())

    def test_no_authority(self):
        view = packet()
        self.assertIs(view, rule.project(view, None, "priority"))
        self.assertIs(view, rule.project(view, {}, "repeat"))
        with self.assertRaises(ValueError):
            rule.project(view, {"a":"ABC"}, "priority")
        with self.assertRaises(ValueError):
            rule.project(view, dict(a="ABC", b="B", c="BCA"), "first")
        view["decisions"].pop(0)
        self.assertIs(view, rule.project(view, {"b":"ABC"}, "priority"))


if __name__ == "__main__":
    unittest.main()
