"""Offline equality with the exposed comparator requests and resulting answers."""
from collections import Counter
import json
from pathlib import Path
import unittest

from full_opponents import HERE, generate_opponent, sha
from release_inputs import iter_release_cards


def read(path):
    return json.loads(path.read_bytes())


class OpponentReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = list(iter_release_cards())

    def test_original_wires(self):
        base = HERE.parent
        rpe = {r["uid"]: r for r in read(base / "rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
               if r["method"] == "RPR_PAPER_FULL" and r.get("reader_requests") and r["actor_status"] == "OK"}
        bench = read(base / "benchpres_matched_paper_v1/PLAN.json")
        bench_wires = {j["unit"]["root_id"]: j["request"] for j in bench["initial_requests"]}
        persist = {r["uid"]: r for p in (base / "persist_author_controls_v2/waves").glob("*.json")
                   for r in read(p)["rows"] if r["method"] == "PB_RUBRIC" and r["actor_status"] == "OK"}
        count = Counter()
        for card in self.cards:
            uid = card["development_uid"]
            if not uid or uid not in (rpe | bench_wires | persist):
                continue
            if uid in rpe:
                row = rpe[uid]
                wires = {**row["reader_requests"], "Actor": row["actor_request"]}
                responses = {**row["reader_responses"], "Actor": row["answer"]}
            elif uid in bench_wires:
                wires = {"Writer": {**bench_wires[uid], "temperature": 1.0}}
                responses = {"Writer": "offline wire comparison"}
            else:
                wires = {"Writer": persist[uid]["actor_request"]}
                responses = {"Writer": persist[uid]["answer"]}

            def replay(stage, wire):
                self.assertTrue(wires.pop(stage) == wire, "Historical comparator wire changed")
                return {"status": "OK", "answer": responses[stage], "request_sha256": sha(wire)}

            card = {k: v for k, v in card.items() if k != "reference"}
            result = generate_opponent(card, replay)
            self.assertFalse(wires)
            self.assertTrue(result == {"status": "OK", "answer": responses.get("Actor", responses.get("Writer"))})
            count[card["domain"]] += 1
        self.assertGreater(count["RPEval"], 100)
        self.assertEqual(count["BenchPreS"], 31)
        self.assertGreater(count["PersistBench"], 20)
        print(dict(count))


if __name__ == "__main__":
    unittest.main()
