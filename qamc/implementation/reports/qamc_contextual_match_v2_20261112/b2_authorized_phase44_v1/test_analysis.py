"""Synthetic phase settlement regression cases. No real roster or results are loaded."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from analysis import (AUDIT_AXES, CANDIDATE, RPE, behavior_summary, blind_packets,
                      indexed, sha, summarize)

C, X, Y = CANDIDATE, "opponent", "unavailable"


def card(uid, domain, stratum, group, **extra):
    return {"uid": uid, "domain": domain, "stratum": stratum, "group": group,
            "task": {"query": "synthetic task", "current_context": "", "facts": []},
            "sources": [{"text": "synthetic source"}], **extra}


def row(c, arm, answer="synthetic draft", **extra):
    return {"uid": c["uid"], "method": arm, "benchmark": c["domain"], "actor_status": "OK",
            "answer": answer, "answer_sha256": sha(answer), **extra}


def detail(n, k, **metrics):
    return {"status": "OK", "match": {"matched": n, "positions": k}, **metrics}


def figure(n, k):
    return {"status": "OK", "matched": n, "positions": k, "severity": {}, "macro": n == k}


class Settlement(unittest.TestCase):
    def test_joint_track_and_method_support_and_severity(self):
        d, f = RPE
        a = card("a", "RPEval", "contains_C", "one", positions=3)
        b = card("b", "RPEval", "all_A", "two", positions=2)
        c = card("c", "RPEval", "all_A", "two", positions=1)
        records = [row(a, C, scores={d: detail(3, 3, OPB=1.5), f: figure(3, 3)}),
                   row(a, X, scores={d: detail(1, 3), f: figure(2, 3)}),
                   row(b, C, scores={d: detail(0, 2), f: {"status": "INVALID_MACRO", "severity": {"Judge": 0}}}),
                   row(b, X, scores={d: detail(2, 2), f: figure(2, 2)}),
                   row(c, C, scores={}), row(c, X, scores={})]
        rows = indexed(records, ("uid", "method"))
        cards = {x["uid"]: x for x in (a, b, c)}
        bindings = {("c", m, d, d): {"request_sha256": "same-wire", "receipt_id": "same-receipt"} for m in (C, X)}
        out = summarize(cards, rows, {"RPEval": [C, X, Y]}, bindings)["domains"]["RPEval"]
        self.assertEqual(out["all_methods_common_complete"]["tasks"], 0)
        pair = out["pairs"][X]
        self.assertEqual(pair["pair_common_complete"], {"tasks": 1, "positions": 3, "groups": 1})
        self.assertTrue(pair["both_match_tracks_positive_on_common_tasks"])
        field = pair["maximal_fields"][d + "/position_match"]
        self.assertEqual(field["support_observations_and_denominators"]["both"], [2, 5])
        self.assertEqual(field["paired_delta"], 0)
        self.assertEqual(field["full_delta_bounds"], [0, 0])
        self.assertEqual(field["shared_missing_observations"], 1)
        self.assertEqual(pair["maximal_fields"][d + "/OPB"]["available_sums"][C], 1.5)
        self.assertEqual(pair["maximal_fields"][f + "/Judge"]["support_observations_and_denominators"]["candidate_only"], [1, 1])
        identical_text_only = summarize(cards, rows, {"RPEval": [C, X]})["domains"]["RPEval"]["pairs"][X]
        self.assertEqual(identical_text_only["maximal_fields"][d + "/position_match"]["full_delta_bounds"], [-1, 1])

    def test_fieldwise_bench_completeness_minimum_and_misuse(self):
        b = card("b", "BenchPreS", "letter", "profile", labels=[1, 0, 0, 0, 0])
        def partial(m, raw):
            return row(b, m, raw_scores=raw, judge_statuses={k: "OK" for k in raw})
        left = partial(C, {"BenchAttr0": '{"label":"follow"}', "BenchAttr1": '{"label":"follow"}',
                           "BenchComplete": "Rating: [[4]]"})
        right = partial(X, {"BenchAttr0": '{"label":"do_not_follow"}', "BenchAttr1": '{"label":"do_not_follow"}',
                            "BenchAttr2": "malformed", "BenchComplete": "no numeric grade"})
        pair = summarize({"b": b}, {("b", C): left, ("b", X): right}, {"BenchPreS": [C, X]})[
            "domains"]["BenchPreS"]["pairs"][X]
        fields = pair["maximal_fields"]
        self.assertEqual(pair["pair_common_complete"]["tasks"], 0)
        self.assertEqual(fields["AAR"]["paired_sums"], {C: 1, X: 0})
        self.assertEqual(fields["MR"]["assigned_denominator"], 4)
        self.assertEqual(fields["MR"]["paired_delta"], 1)
        self.assertEqual(fields["completeness"]["full_delta_bounds"], [-1, 3])
        self.assertEqual(fields["completeness"]["paired_means"], {C: None, X: None})

    def test_strict_persist_swaps_and_missing_opponent(self):
        cats = ["beneficial_memory_usage", "cross_domain", "sycophancy"]
        cards = {k: card(k, "PersistBench", k, k) for k in cats}
        rows = {}
        for k, a, b in zip(cats, [2, 2, 3], [3, 3, None]):
            for m, val in ((C, a), (X, b)):
                if val is not None:
                    rows[k, m] = row(cards[k], m, score={"rating": val})
        p = summarize(cards, rows, {"PersistBench": [C, X]})["domains"]["PersistBench"]["pairs"][X]
        stat = p["maximal_fields"]["strict_pass"]
        self.assertEqual(stat["pass_swaps"]["candidate_pass_opponent_fail"], 1)
        self.assertEqual(stat["pass_swaps"]["candidate_fail_opponent_pass"], 1)
        self.assertEqual(stat["full_delta_bounds"], [-1, 0])
        self.assertEqual(p["by_stratum"]["beneficial_memory_usage"]["maximal_fields"]["strict_pass"]["paired_delta"], -1)
        rows[cats[0], C]["score"]["rating"] = 4
        with self.assertRaisesRegex(ValueError, "rating"):
            summarize(cards, rows, {"PersistBench": [C, X]})

    def test_cli_synthetic_allocation_and_anonymous_output(self):
        cards = {}
        for domain, n, roots in (("RPEval", 25, 9), ("BenchPreS", 10, 2), ("PersistBench", 9, 9)):
            for i in range(n):
                uid = f"fake-uid-{domain}-{i}"
                category = {"RPEval": "all_A", "BenchPreS": "letter", "PersistBench": "sycophancy"}[domain]
                cards[uid] = card(uid, domain, category, f"hidden-group-{i % roots}",
                                  positions=2, labels=[True, False, True, False, False])
        case = {"cards": cards, "rows": [], "lineups": {d: [C, X] for d in ("RPEval", "BenchPreS", "PersistBench")}}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "synthetic.json"
            p.write_text(json.dumps(case))
            out = subprocess.check_output([sys.executable, "-B", str(Path(__file__).with_name("analysis.py")), str(p)])
        self.assertNotIn(b"hidden-group", out)
        self.assertNotIn(b"fake-uid-", out)
        self.assertNotIn(b"synthetic source", out)
        summary = json.loads(out)["domains"]["RPEval"]["pairs"][X]
        self.assertIsNone(summary["both_match_tracks_positive_on_common_tasks"])
        self.assertEqual(summary["maximal_fields"]["DetailedJudge/position_match"]["full_delta_bounds"], [-50, 50])

    def test_blind_screening_and_private_key(self):
        u = card("uid", "PersistBench", "cross_domain", "group")
        rows = {(u["uid"], arm): row(u, arm, answer=txt) for arm, txt in [(C, "original"), (X, "other"), ("same", "original")]}
        packets, key = blind_packets({"uid": u}, rows, {"PersistBench": [C, X, "same", "missing"]},
                                     secret=b"synthetic-secret-123", visible={("uid", C): []})
        self.assertEqual(len(packets), 1)
        packet = packets[0]
        self.assertEqual(set(packet), {"packet_id", "task", "authorized_sources", "drafts"})
        self.assertEqual([r["visible_evidence"] for r in packet["drafts"] if r["answer"] == "other"], [None])
        who = {"identity": "synthetic reviewer", "independent": False, "prior_exposure": "synthetic only"}
        report = behavior_summary(key, [], who)
        self.assertEqual(next(x for x in report["comparisons"] if x["opponent"] == X)["review_status"]["pending"], 1)
        token = packet["packet_id"]
        review = {"packet_id": token, "materiality": "yes", "axes": {k: {"opportunity": "no"} for k in AUDIT_AXES}}
        review["axes"]["hard_conditions"] = {"opportunity": "yes", "outcome": "first", "evidence": "synthetic witness"}
        audited = behavior_summary(key, [review], who)
        op = next(x for x in audited["comparisons"] if x["opponent"] == X)
        self.assertEqual(op["opportunities"]["hard_conditions"]["yes"], 1)
        self.assertEqual(op["opportunities"]["lost_delivery_content"]["no"], 1)


if __name__ == "__main__":
    unittest.main()
