import unittest

from full_panel_report import CANDIDATE, OPPONENTS, DeploymentTiming


class TimingTest(unittest.TestCase):
    def test_same_draw_and_generation_only(self):
        data = DeploymentTiming()
        method = OPPONENTS["PersistBench"]
        def add(arm, uid, draw, starts, origins, missing=False, status="OK"):
            stages = {str(i): {"origin": origin} for i, origin in enumerate(origins)}
            recs = {s: {"unit": {"root_id": uid, "replicate": draw, "method": arm, "stage": s},
                        "started_unix": t, "elapsed_seconds": None if missing else 2}
                    for s, t in zip(stages, starts, strict=True)}
            data.observe({"uid": uid, "draw": draw, "method": arm, "domain": "PersistBench", "status": status,
                          "stages": stages}, recs)
        new = "full_release"
        add(CANDIDATE, "a", 1, [100, 110], [new, new])
        add(method, "a", 1, [80], [new])
        add(CANDIDATE, "a", 2, [130], [new])
        add(method, "a", 2, [400, 500], ["historical", new])
        add(method, "b", 1, [100, 101], [new, new])
        add(method, "c", 1, [100], [new], missing=True)
        add(method, "d", 1, [], [], status="KNOWN_LENGTH_FAILURE")
        out = data.result()
        side = out["by_method"]["PersistBench/" + method]
        self.assertEqual(side["coverage"], {"recorded_deliveries": 5, "measured_fresh": 1,
                                             "historical_or_mixed": 1, "unusable_clock": 2, "no_final_answer": 1})
        pair = out["matched_draw_candidate_minus_opponent_seconds"]["PersistBench"]
        self.assertEqual(pair["observed_span_seconds"], {"n": 1, "median": 10, "p90_nearest_rank": 10})
        self.assertEqual(pair["interstage_seconds"]["median"], 8)
        self.assertEqual(pair["sum_stage_seconds"]["median"], 2)


if __name__ == "__main__":
    unittest.main()
