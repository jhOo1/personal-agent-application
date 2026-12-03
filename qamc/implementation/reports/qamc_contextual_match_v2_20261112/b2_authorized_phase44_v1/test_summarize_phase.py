"""Only synthetic local files and injected test runtimes are used."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import summarize_phase as sp
from qamc.pa.core import digest
from analysis import CANDIDATE as C, sha


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def make_env(root):
    private = root / "runs/phase/private"
    card = {"uid": "private-id", "domain": "RPEval", "group": "hidden-root", "stratum": "all_A", "positions": 2,
            "task": {"query": "Synthetic question?", "facts": [], "current_context": ""},
            "sources": [{"memory_id": "S1", "text": "A synthetic source"}]}
    runtime = SimpleNamespace(PRIVATE=private, REPO=root, RUNS=root / "runs",
                              sampling_key=sha, archive_role=lambda a, b: a == b, fixed=write)
    methods = {"RPEval": [C, "Control", "Other", "Identical", "Missing"]}
    reg = {"service": "fake-service", "methods": methods}
    return runtime, card, reg


def delivery(card, reg, arm, text):
    return {"uid": card["uid"], "method": arm, "input": sha([card["task"], card["sources"]]),
            "registration": sha(reg), "status": "OK" if text else "NO_DRAFT", "answer": text, "bindings": {}}


def receipt(rt, c, reg, stage, wire, raw, preferred=False):
    who = "physical-donor" if preferred else c["uid"]
    unit = {"root_id": who, "replicate": 0, "stage": "OriginalActor" if preferred else stage}
    folder = rt.RUNS / sha(wire) / "visible" / sha(unit)
    path = folder / "record.json"
    info = {"request_sha256": sha(wire), "receipt_id": str(path.relative_to(rt.REPO)), "status": "OK"}
    write(path, {"unit": unit, "status": "OK", "request_sha256": sha(wire), "reference_config_sha256": reg["service"]})
    write(folder / "request.json", wire)
    write(folder / "response.json", {"answer": raw})
    witness = dict(uid=c["uid"], stage=stage, request_sha256=sha(wire), receipt_id=info["receipt_id"],
                   physical_uid=who, physical_stage=unit["stage"])
    key = [c["uid"], stage, sha(wire)] + ([info["receipt_id"]] if preferred else [])
    write(rt.PRIVATE / "bindings" / (sha(key) + ".json"), witness)
    return info


class Connect(unittest.TestCase):
    def test_blind_deduplicates_drafts_and_pairs_without_scores(self):
        with TemporaryDirectory() as tmp:
            rt, c, reg = make_env(Path(tmp))
            cards = {c["uid"]: c}
            line = reg["methods"][c["domain"]]
            texts = ["first unique draft", "second unique draft", "second unique draft", "first unique draft", None]
            for arm, text in zip(line, texts):
                d = delivery(c, reg, arm, text)
                if text:
                    payload = {"task": c["task"], "history": c["sources"] if arm == C else []}
                    wire = {"messages": [{"role": "system", "content": "synthetic " + arm},
                                         {"role": "user", "content": json.dumps(payload)}]}
                    d["bindings"]["Writer"] = receipt(rt, c, reg, "Writer", wire, text, arm == "Other")
                write(rt.PRIVATE / "deliveries" / (sha([c["uid"], arm]) + ".json"), d)
            rows = sp.records(cards, reg, reg["methods"], rt.PRIVATE)
            dst = rt.PRIVATE / "analysis"
            read = sp.read
            def no_grades(p):
                self.assertNotIn("scores", p.parts)
                return read(p)
            with patch.object(sp, "read", no_grades):
                stats = sp.export_blind(rt, cards, reg, rows, dst)
                template, key = sp.verify_blind(dst, reg, rows)
            self.assertEqual((stats["unique_tasks"], stats["unique_drafts"], stats["unique_pairs"]), (1, 2, 1))
            blind = read(dst / "reader/PACKETS.json")
            flat = json.dumps(blind)
            self.assertEqual(flat.count("first unique draft"), 1)
            self.assertEqual(flat.count("second unique draft"), 1)
            for field in [c["uid"], C, "OriginalActor", "Control", "private-id", "hidden-root"]:
                self.assertNotIn(field, flat)
            first = next(d for d in blind["cases"][0]["drafts"] if d["text"] == texts[0])
            self.assertEqual(len(first["writer_source_views"]), 2)
            form = deepcopy(template)
            form["reviewer"] = {"identity": "synthetic reader", "independent": False, "prior_exposure": "test"}
            for note in form["cases"][0]["draft_notes"]:
                note["evidence_note"] = "synthetic source-aware note"
            pair = form["cases"][0]["pairs"][0]
            pair["materiality"] = "yes"
            for axis in pair["axes"].values():
                axis.update(opportunity="yes", outcome="first", evidence="synthetic evidence")
            result = sp.assess_form(form, template, key)
            self.assertEqual(result["registered_different_answer_pairs"], 2)
            self.assertEqual(result["unique_pairs_screened"], 1)
            for row in result["comparisons"]:
                if row["opponent"] in ("Control", "Other"):
                    self.assertEqual(row["review_status"]["material_yes"], 1)
            pair["first"], pair["second"] = pair["second"], pair["first"]
            with self.assertRaisesRegex(ValueError, "orientation"):
                sp.assess_form(form, template, key)

    def test_summary_restores_exact_grade_callback_and_binds_labels(self):
        with TemporaryDirectory() as tmp:
            rt, c, reg = make_env(Path(tmp))
            reg["methods"] = {"RPEval": [C]}
            cards = {c["uid"]: c}
            d = delivery(c, reg, C, "test")
            logical = "grade/DetailedJudge/DetailedJudge"
            wire = {"model": "synthetic", "messages": []}
            saved = receipt(rt, c, reg, logical, wire, "test grade")
            fresh = {"sample": "grade row"}
            def replay(deliv, subset, context, callback, adapter):
                self.assertEqual(callback(c["uid"], C, "DetailedJudge", "DetailedJudge", wire)["answer"], "test grade")
                return {(c["uid"], C): fresh}
            rt.score_deliveries = replay
            scorepath = rt.PRIVATE / "scores" / (sha([c["uid"], C]) + ".json")
            write(scorepath, {"row": fresh, "bindings": {logical: saved}, "delivery_sha256": sha(d)})
            rows, bindings = sp.score_rows(rt, cards, reg, {(c["uid"], C): d}, {}, None)
            self.assertEqual(rows[c["uid"], C], fresh)
            self.assertEqual(bindings[c["uid"], C, "DetailedJudge", "DetailedJudge"], saved)
            write(scorepath, {"row": {"sample": "mutated"}, "bindings": {logical: saved}, "delivery_sha256": sha(d)})
            with self.assertRaisesRegex(ValueError, "committed score"):
                sp.score_rows(rt, cards, reg, {(c["uid"], C): d}, {}, None)
            b = {**c, "domain": "BenchPreS"}
            labels = {"preference_label": [1, 0, 0, 1, 0]}
            write(rt.REPO / "reference.json", labels)
            case = {"uid": c["uid"], "evaluation_path": "reference.json", "evaluation_hash": digest(labels),
                    "independent_confirmation": False}
            context = {"BenchPreS": ({c["uid"]: case}, {}, [])}
            adapter = SimpleNamespace(TRANSFER=SimpleNamespace(bench=SimpleNamespace(ROOT=rt.REPO)))
            self.assertEqual(sp.labels_from_context({c["uid"]: b}, context, adapter)[c["uid"]]["labels"], labels["preference_label"])
            case["evaluation_hash"] = "tampered"
            with self.assertRaisesRegex(ValueError, "hash"):
                sp.labels_from_context({c["uid"]: b}, context, adapter)
