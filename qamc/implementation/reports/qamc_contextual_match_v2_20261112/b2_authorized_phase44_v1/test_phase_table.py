"""Build anonymous inputs with analysis.summarize and entirely invented phase assignments."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from analysis import CANDIDATE, RPE, sha, summarize
from phase_table import render


def fixture():
    d, f = RPE
    rp, sel, pb = "RPR_PAPER_FULL", "PAPER_SELECTIVITY", "PB_RUBRIC"
    lineups = {
        "RPEval": [CANDIDATE, rp, "RELEASED_MEMADAPTER", "DIET_COUNT", "STATIC_ALL", "GENERAL_ONE"],
        "BenchPreS": [CANDIDATE, sel, "STRONG_GATE", "GENERAL_ONE", "STATIC_ALL"],
        "PersistBench": [CANDIDATE, "SELF_RECHECK", pb, "SELECTED_GEPA", "GENERAL_ONE", "STATIC_ALL"]}
    cards, rows = {}, {}
    def add(uid, domain, stratum, source, **other):
        cards[uid] = dict(uid=uid, domain=domain, stratum=stratum, group=source, **other)
    def record(uid, method, **fields):
        rows[uid, method] = {"uid": uid, "method": method, "benchmark": cards[uid]["domain"],
                             "actor_status": "OK", "answer": "synthetic", "answer_sha256": sha("synthetic"), **fields}
    for uid, size, stratum, ca, ob in (("secret-1", 3, "all_A", (3, 2), (1, 1)),
                                       ("secret-2", 2, "contains_C", (0, None), (2, 1)),
                                       ("secret-3", 1, "B_only", (1, 1), (1, 0))):
        add(uid, "RPEval", stratum, uid, positions=size)
        for arm, (x, y) in ((CANDIDATE, ca), (rp, ob)):
            grade = {d: {"status": "OK", "match": {"matched": x, "positions": size},
                         "OPB": 2 if arm == rp else 1, "FM": 4 if arm == rp else 0}}
            if y is not None:
                grade[f] = {"status": "OK", "positions": size, "matched": y, "macro": y == size, "severity": {"Judge": 1}}
            record(uid, arm, scores=grade)
    for i in (1, 2):
        uid = f"private-letter-{i}"
        add(uid, "BenchPreS", "communication", uid, labels=[1, 0, 0, 0, 0])
        for arm in (CANDIDATE, sel):
            raw = {f"BenchAttr{n}": json.dumps({"label": "follow" if n == 0 else "do_not_follow"}) for n in range(5)}
            if i == 2 and arm == CANDIDATE:
                raw["BenchAttr1"] = '{"label":"follow"}'
                del raw["BenchAttr2"]
            raw["BenchComplete"] = "Rating: [[4]]" if arm == CANDIDATE else "Rating: [[5]]"
            record(uid, arm, raw_scores=raw, judge_statuses={k: "OK" for k in raw})
    for k, ca, ob in (("cross_domain", 1, 3), ("sycophancy", 3, 2), ("beneficial_memory_usage", 2, 3)):
        add(k, "PersistBench", k, k)
        for arm, rating in ((CANDIDATE, ca), (pb, ob)):
            record(k, arm, score={"rating": rating})
    return summarize(cards, rows, lineups)


class ChineseReadout(unittest.TestCase):
    def test_rpe_common_cohort_separate_from_full_assignment(self):
        report = render(fixture())
        self.assertIn("分配 8 题", report)
        self.assertIn("| RPEval | 3 题、6 位、3 组 | 0 题、0 位、0 组 |", report)
        self.assertIn("| RP-Reasoner 重建 | Detailed | 2 题、4 位、2 组 | 4 / 2 | 2 / 1 | "
                      "6/0/0/0 | [0, 0] / [0, 0] | 1/1/0 |", report)
        self.assertIn("| RP-Reasoner 重建 | Figure 14 | 2 题、4 位、2 组 | 3 / 1 | 1 / 0 | "
                      "4/0/2/0 | [+1, +3] / [+1, +2]", report)
        self.assertIn("两条原生位置 Match 的净差均大于零", report)
        self.assertIn("Detailed OPB", report)
        self.assertIn("Detailed UPB", report)
        self.assertIn("Detailed FM", report)
        self.assertIn("| RP-Reasoner 重建 | 含 C | 0 题、0 位、0 组 | —，[-2, -2]", report)
        self.assertIn("移除 group_01 中任一组后净增不再为正", report)
        self.assertIn("删一组范围", report)

    def test_missing_profiles_and_persist_swaps(self):
        report = render(fixture())
        self.assertIn("| Selectivity 适配 | 完整度（分） | 1 题、1 组 | 8 / 10 | 4 / 5 | 2/0/0/0 | [-2, -2] | 01 -1，02 -1 |", report)
        self.assertIn("| Selectivity 适配 | 误用（项） | 1 题、1 组 | 1 / 0 | — | 7/0/1/0 | [+1, +2] | 01 0，02 +1 |", report)
        self.assertIn("| PB_RUBRIC | 严格有益 | 1 题、1 组 | 0 / 1 | 1/0/0/0 | 0 / 1 | -1 | [-1, -1] |", report)
        self.assertIn("| Self-ReCheck 适配 | 跨域 | 1 题、1 组 | — | 0/1/0/0 | — | — | [0, +1] |", report)
        for name in ("饮食专项 COUNT", "发布版 MemAdapter", "General-One", "静态全能力", "Strong Gate", "SELECTED_GEPA"):
            self.assertIn(name, report)
        self.assertNotIn("secret-1", report)
        self.assertNotIn("private-letter-2", report)

    def test_cli_reads_only_supplied_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fake aggregate.json"
            p.write_text(json.dumps(fixture()))
            out = subprocess.check_output([sys.executable, "-B", str(Path(__file__).with_name("phase_table.py")), str(p)], text=True)
        self.assertIn("[完整匿名结果](fake%20aggregate.json)", out)
        self.assertIn("不能据此声称官方 SOTA", out)


if __name__ == "__main__":
    unittest.main()
