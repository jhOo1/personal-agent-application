"""Check manuscript values and reject partial or invalid observations offline."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

import des2gen_remaining_results as r
from test_des2gen_remaining import ARCHIVE, ASSETS, PRIVATE


class Tests(unittest.TestCase):
    def test_missing_split(self):
        roster = {f"{g}-{i:03d}": None for g in r.d.GROUPS for i in range(150)}
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "des2gen-remaining" / r.d.NAME
            folder.mkdir(parents=True)
            for key in list(roster)[:-1]:
                (folder / (key + ".json")).touch()
            with self.assertRaisesRegex(ValueError, "299/300"):
                r.fresh(Path(tmp), ASSETS, roster)

    def test_cluster_and_units(self):
        a = dict(Micro=1, Macro=1, Judge=1, UPB=1)
        b = dict(Micro=0, Macro=0, Judge=2, UPB=0)
        rows = {"one": (0, 1, a, b), "two": (0, 1, b, a), "three": (1, 1, a, b)}
        result = r.paired(rows, 1000)
        self.assertEqual(result["questions"], 2)
        self.assertEqual(result["metrics"]["Macro"]["ci"], [-100, 0])
        self.assertEqual(result["metrics"]["Judge"]["ci"], [0, 1])
        self.assertEqual(result["metrics"]["UPB"]["better"], 2)
        self.assertEqual(result["metrics"]["Judge"]["delta"], 0.3333)

    @unittest.skipUnless(ARCHIVE.exists() and ASSETS.is_dir(), "Requires private historical panel")
    def test_archived_table(self):
        result = r.report(PRIVATE, archived_only=True)
        self.assertEqual(result["paired"]["questions"], 185)
        self.assertEqual(result["paired"]["n"], 300)
        for f in ("Micro", "Macro"):
            original = r.co.load("comparator_stats")["advice"]["paired"]["metrics"][f]
            self.assertEqual(result["paired"]["metrics"][f], original)
        for arm, expected in (
            ("des2gen", [86.67, 86.67, 0.91, 69.99, 40, 2.19, 72.61, 63.33, 1.55, 0.12]),
            ("candidate", [84.67, 84.67, 0.97, 89.04, 68.67, 1.26, 88.35, 76.67, 1.11, 0.61]),
        ):
            actual = [round(v, 2) for group in result[arm].values() for v in group.values()]
            self.assertEqual(actual, expected)

    @unittest.skipUnless(ASSETS.is_dir(), "Requires pinned assets")
    def test_full_index_with_identical_control_fixture(self):
        groups = r.OLD | r.d.GROUPS
        qamc = r.candidate(dict(r.d.cases(ASSETS, groups)))
        fixture = {k: v[2] for k, v in qamc.items()}
        with patch.object(r.co, "DRAWS", 100):
            panel = r.panel(qamc, fixture, groups)
        self.assertEqual(panel["paired"]["metrics"]["Micro"]["denominator"], 1906)
        self.assertEqual(panel["paired"]["metrics"]["Macro"]["denominator"], 600)
        self.assertEqual(panel["paired"]["metrics"]["Macro"]["ci"], [0, 0])
        label = "implicit-single-000"
        saved = fixture.pop(label)
        with self.assertRaisesRegex(ValueError, "Incomplete paired"):
            r.panel(qamc, fixture, groups)
        fixture[label] = dict(saved, Judge=None)
        with self.assertRaisesRegex(ValueError, "Invalid or missing"):
            r.panel(qamc, fixture, groups)


if __name__ == "__main__":
    unittest.main()
