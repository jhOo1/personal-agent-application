"""Use invented rows to verify field isolation, eligibility bounds and repeated slots."""
import json
import tempfile
import unittest
from pathlib import Path

from phase import SERVICE, b_coverage, bound_decision, group_bound, metadata, project, schedule, stage_cap


class PhaseTest(unittest.TestCase):
    def test_metadata_and_limited_offline_projection(self):
        wide, native = {}, {}
        for i in range(25):
            u = f"rpeval/formal_multi_v1/invented/{i}"
            base = {"group": f"group-{i%9}", "positions": 3}
            frame = {"messages": [{"role": "user", "content": "判断输出是否严格符合用户intent: ABC"}]}
            wide[u] = {**base, "domain": "RPEval", "partition": "phase_check",
                       "score_frames": {"DetailedJudge": frame}, "task": {"query": "NEVER_DECODE"}}
            native[u] = {**base, "history_open": i < 3}
        wide["different_benchmark/phase"] = {"domain": "EXCLUDED", "partition": "phase_check",
                                               "task": {"query": "NEVER_DECODE"}}
        with tempfile.TemporaryDirectory() as tmp:
            w, n = Path(tmp)/"wide", Path(tmp)/"native"
            for path, cards in ((w, wide), (n, native)):
                body = json.dumps({"cards": cards,"service": SERVICE}, ensure_ascii=False, indent=2)
                path.write_text(body.replace('"NEVER_DECODE"', 'invalid-unselected-json-value'))
            with project(w) as a, project(n) as b:
                roster = metadata(a, b)
                open_ids = [u for u,c in roster.items() if c["open"]]
                self.assertEqual(group_bound(roster, open_ids), {"groups": 3,"tasks": 3,"positions": 9})
                self.assertEqual(bound_decision(3), "STOP_INSUFFICIENT_CHANGE_GROUPS")
                self.assertEqual(b_coverage(a, roster)["B_groups"], 3)
                subset = {u: ["M0"] for u in open_ids}
                self.assertEqual(b_coverage(a, roster, subset)["B_positions"], 0)
                subset[open_ids[0]] = ["M1"]
                self.assertEqual(b_coverage(a, roster, subset)["B_groups"], 1)

    def test_shared_thresholds_and_fresh_slots(self):
        self.assertEqual(bound_decision(5), "CHECK_B_COVERAGE")
        self.assertEqual(bound_decision(5, {"B_groups": 2, "B_additional_unknown_groups": 0}),
                         "STOP_INSUFFICIENT_B_GROUPS")
        self.assertEqual(bound_decision(5, {"B_groups": 2, "B_additional_unknown_groups": 1}),
                         "INCONCLUSIVE_B_COVERAGE")
        self.assertEqual(bound_decision(5, {"B_groups": 3, "B_additional_unknown_groups": 0}), "CONTINUE")
        assignments = schedule(["fiction-x", "fiction-y"])
        self.assertEqual(len(set(assignments)), 8)
        self.assertEqual([a for _,_,a in assignments], ["B2", "COMPACT", "COMPACT", "B2",
                                                        "COMPACT", "B2", "B2", "COMPACT"])
        self.assertEqual(sum(stage_cap(25,25,25).values()), 375)


if __name__ == "__main__":
    unittest.main()
