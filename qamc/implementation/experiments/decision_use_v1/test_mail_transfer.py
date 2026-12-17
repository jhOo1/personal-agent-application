"""Protect the paired mail design and the unit of inference."""
from itertools import product
from pathlib import Path
import unittest

from mail_transfer import ARMS, MODELS, NAME, digest, estimate, panel, score
from mail_run import LOCK


class MailTests(unittest.TestCase):
    def test_pairs(self):
        cases = panel(Path(__file__).parent)
        self.assertEqual(digest([NAME, MODELS, ARMS, cases, 1.0, 16384]), LOCK)
        for i in range(72):
            for s in range(2):
                blocks = []
                for k in range(4):
                    text, target = cases[f"{i:02}{s}{k}"]
                    memory, tail = text.rsplit("\n\nWrite a complete message", 1)
                    header, body = memory.rsplit("\n\n", 1)
                    if k == 0:
                        base = header, tail, target
                    self.assertEqual((header, tail, target), base)
                    blocks.append(body.splitlines())
                full, only, neutral, competing = blocks
                self.assertEqual(list(map(len, blocks)), [9, 3, 6, 6])
                self.assertEqual(set(only), set(neutral) & set(competing))
                self.assertEqual(set(full), set(neutral) | set(competing))
                for lines in blocks[1:]:
                    self.assertEqual(lines, [line for line in full if line in lines])
                self.assertEqual(len(" ".join(neutral).split()), len(" ".join(competing).split()))

    def test_fields(self):
        target = ["[Next steps]", "Kind regards", 2, "Elm Park", "ABC-135"]
        valid = "**Subject:** [Next steps] Plans\n\n- Elm Park\n* ABC-135\n\nKind regards,\nAlex Chen"
        self.assertEqual(score(valid, target), [1]*5)
        self.assertEqual(score(valid.replace("[Next steps]", "[For review]"), target), [0, 1, 1, 1, 1])
        self.assertEqual(score(valid.replace("Kind regards", "Best wishes"), target), [1, 0, 1, 1, 1])
        self.assertEqual(score(valid.replace("* ABC", "DEF"), target), [1, 1, 0, 1, 0])
        self.assertEqual(score("", target), [0]*5)

    def test_cluster_p(self):
        for v in ([1, 0, 1, 2, 1, 3], [1, -3, -1, 1, 2, 1], [0, 0, 0]):
            scores = [sum(a*b for a,b in zip(v, signs)) for signs in product((-1, 1), repeat=len(v))]
            expected = sum(abs(x) >= abs(sum(v)) for x in scores) / len(scores)
            self.assertEqual(estimate(v, 6)[3], expected)


if __name__ == "__main__":
    unittest.main()
