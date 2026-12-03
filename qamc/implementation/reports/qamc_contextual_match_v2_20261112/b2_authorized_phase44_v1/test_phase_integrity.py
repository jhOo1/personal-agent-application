"""Synthetic first-draw and endpoint checks; does not load any phase data or transport."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from phase_integrity import ArchiveIndex, UnknownFirstDraw, exact_file_set, sha, verify_delivery, verify_score


def put(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value))


def role(current,old):
    return current==old or (current=="Writer" and old=="SharedActor")


class IntegrityTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo=Path(tmp.name).resolve()
        self.private=self.repo/"phase"
        self.reg={"service":"s"}
        self.card={"uid":"a","task":"public task","sources":[]}
        self.wire={"messages":[{"role":"user","content":"synthetic"}]}
        self.grade_wire={"messages":[{"role":"user","content":"native: rendered draft"}]}

    def physical(self,stage,wire,*,name="archive",rep=0,ts=5,visible=True,status="OK",answer="draft",uid="a"):
        directory=self.repo/name
        directory.mkdir(exist_ok=True)
        db=directory/"samples.sqlite"
        u={"root_id":uid,"stage":stage,"replicate":rep,"method":"m","protocol_sha256":"p"}
        key,digest=sha(u),sha(wire)
        path=directory/"visible"/key/"record.json"
        with sqlite3.connect(db) as c:
            c.execute("create table if not exists samples(unit_key,unit_json,request_sha,status)")
            c.execute("insert into samples values(?,?,?,?)",(key,json.dumps(u),digest,
                      "COMPLETE" if visible and status=="OK" else "FAILED_DELIVERY_UNKNOWN"))
        if visible:
            put(path,{"reference_config_sha256":"s","unit":u,"request_sha256":digest,"started_unix":ts,"status":status})
            put(path.with_name("request.json"),wire)
            put(path.with_name("response.json"),{"answer":answer})
        return db,path,(key,digest,uid,stage)

    def bind(self,stage,wire,path):
        h=sha(wire)
        relative=str(path.relative_to(self.repo))
        b={"uid":"a","stage":stage,"request_sha256":h,"receipt_id":relative}
        put(self.private/"bindings"/(sha(["a",stage,h])+".json"),b)
        return {"request_sha256":h,"receipt_id":relative,"status":"OK"}

    def test_unknown_not_replaced_by_visible_later_or_fresh_draw(self):
        db,_,cert=self.physical("SharedActor",self.wire,visible=False)
        db2,path,_=self.physical("Writer",self.wire,name="b",ts=20)
        for stops,expected in (((),None),((cert,),path)):
            ix=ArchiveIndex("s",role,proven_unsent=stops)
            ix.add_journal(db,["a"],first_replicate=0)
            if not stops:
                with self.assertRaises(UnknownFirstDraw):
                    ix.lookup("a","Writer",self.wire)
            ix.add_journal(db2,["a"],first_replicate=0)
            if stops:
                self.assertEqual(ix.lookup("a","Writer",self.wire),expected)
            else:
                with self.assertRaises(UnknownFirstDraw):
                    ix.lookup("a","Writer",self.wire)

    def test_first_failure_kept_and_second_replicate_excluded(self):
        db,path,_=self.physical("Writer",self.wire,status="HTTP_ERROR",ts=1)
        self.physical("Writer",self.wire,rep=1,ts=.5)
        ix=ArchiveIndex("s",role)
        ix.add_journal(db,["a"],first_replicate=0)
        self.assertEqual(ix.lookup("a","Writer",self.wire),path)
        self.assertIsNone(ix.lookup("a","ExtensionRoute",self.wire))

    def test_conflicting_unsent_proof_and_stale_request_rejected(self):
        db,path,cert=self.physical("Writer",self.wire)
        with self.assertRaises(ValueError):
            ArchiveIndex("s",role,[cert]).add_journal(db,["a"],first_replicate=0)
        ix=ArchiveIndex("s",role)
        ix.add_journal(db,["a"],first_replicate=0)
        put(path.with_name("request.json"),self.grade_wire)
        with self.assertRaises(ValueError):
            ix.lookup("a","Writer",self.wire)

    def test_named_cross_uid_requires_rederived_preferred_path(self):
        _,path,_=self.physical("original_actor",self.wire,uid="historical-donor")
        relative=str(path.relative_to(self.repo))
        h=sha(self.wire)
        blob={"uid":"a","stage":"Writer","request_sha256":h,"receipt_id":relative,
              "physical_uid":"historical-donor","physical_stage":"original_actor"}
        put(self.private/"bindings"/(sha(["a","Writer",h,relative])+".json"),blob)
        saved={"request_sha256":h,"receipt_id":relative,"status":"OK"}
        data={"uid":"a","method":"original","input":sha(["public task",[]]),"registration":sha(self.reg),
              "bindings":{"Writer":saved},"answer":"draft","status":"OK"}
        params=self.reg,self.repo,self.private,role
        def generate(ask):
            return {"status":"OK","answer":ask("Writer",self.wire)["answer"]}
        calls=[]
        def named(stage,wire):
            calls.append((stage,wire))
            return path
        verify_delivery(data,self.card,"original",*params,generate,preferred=named)
        self.assertEqual(calls,[("Writer",self.wire)])
        with self.assertRaises((ValueError,FileNotFoundError)):
            verify_delivery(data,self.card,"original",*params,generate)
        with self.assertRaises(ValueError):
            verify_delivery(data,self.card,"original",*params,generate,preferred=lambda *_:self.repo/"wrong")
        # A different logical slot must not self-authorize by editing physical_uid.
        put(self.private/"bindings"/(sha(["a","Writer",h])+".json"),blob)
        with self.assertRaises(ValueError):
            verify_delivery(data,self.card,"original",*params,generate)

    def test_new_same_uid_format_and_generic_first_draw(self):
        _,path,_=self.physical("SharedActor",self.wire)
        saved=self.bind("Writer",self.wire,path)
        slot=self.private/"bindings"/(sha(["a","Writer",sha(self.wire)])+".json")
        put(slot,{**json.loads(slot.read_text()),"physical_uid":"a","physical_stage":"SharedActor"})
        data={"uid":"a","method":"m","input":sha(["public task",[]]),"registration":sha(self.reg),
              "bindings":{"Writer":saved},"answer":"draft","status":"OK"}
        def generate(ask):
            return {"status":"OK","answer":ask("Writer",self.wire)["answer"]}
        args=self.reg,self.repo,self.private,role
        verify_delivery(data,self.card,"m",*args,generate,expected_first=lambda *_:path)
        with self.assertRaises(ValueError):
            verify_delivery(data,self.card,"m",*args,generate,expected_first=lambda *_:self.repo/"another-first")

    def test_missing_preferred_slot_reproduced_without_new_dispatch(self):
        class Missing(Exception):
            pass
        def missing(*_):
            raise Missing
        def generate(ask):
            try:
                ask("Writer",self.wire)
            except Missing:
                return {"answer":None,"status":"MISSING_ASSIGNED_FIRST_RECEIPT"}
            self.fail("Missing named slot issued a request")
        data={"uid":"a","method":"m","input":sha(["public task",[]]),"registration":sha(self.reg),
              "bindings":{},"answer":None,"status":"MISSING_ASSIGNED_FIRST_RECEIPT"}
        verify_delivery(data,self.card,"m",self.reg,self.repo,self.private,role,generate,preferred=missing)

    def test_standalone_verifier_complete_synthetic_roster(self):
        import verify_endpoints as tool
        case={**self.card,"domain":"RPEval","score_frames":"hidden","stratum":"hidden"}
        reg={"service":"s"}
        db,wpath,_=self.physical("Writer",self.wire)
        _,gpath,_=self.physical("grade/test/test",self.grade_wire)
        ix=ArchiveIndex("s",role)
        ix.add_journal(db,["a"],first_replicate=0)
        gen={"Writer":self.bind("Writer",self.wire,wpath)}
        gs={"grade/test/test":self.bind("grade/test/test",self.grade_wire,gpath)}
        data={"uid":"a","method":"q","input":sha(["public task",[]]),"registration":sha(reg),
              "bindings":gen,"status":"OK","answer":"draft"}
        row={"uid":"a","method":"q","actor_status":"OK","answer":"draft","grade":"draft"}
        path=sha(["a","q"])+".json"
        put(self.private/"deliveries"/path,data)
        put(self.private/"scores"/path,{"row":row,"bindings":gs,"delivery_sha256":sha(data)})
        def scoring(delivery,cards,context,ask,adapter):
            self.assertEqual(delivery["a","q"]["answer"],"draft")
            grade=ask("a","q","test","test",self.grade_wire)["answer"]
            return {("a","q"):{**row,"grade":grade}}
        rt=SimpleNamespace(CANDIDATE="q",PARENT="b",STATIC="s",METHODS={"RPEval":["q"]},
              REPO=self.repo,PRIVATE=self.private,archive_role=role,index_archive=lambda *args:ix,
              candidate=lambda task,sources,ask:{"status":"OK","answer":ask("Writer",self.wire)["answer"]},
              score_deliveries=scoring)
        adapters={"phase_run":rt,"opponent_archive":SimpleNamespace(first_receipt=None),"opponents":SimpleNamespace(generate=None),
            "extension_trial":SimpleNamespace(),"closure_audit":SimpleNamespace(transfer_context=lambda cards:{}),
            "summarize_phase":SimpleNamespace(labels_from_context=lambda cards,*args:cards),
            "analysis":SimpleNamespace(slots=lambda c:[SimpleNamespace(required=True,metric="match",weight=2)],
                                       score_value=lambda *args:1)}
        with patch.dict("sys.modules",adapters), patch.object(tool,"registered",return_value=({"a":case},reg)):
            self.assertEqual(tool.run("deliveries")["verified_scores"],0)
            summary=tool.run("scores")
            self.assertEqual(summary["verified_scores"],1)
            self.assertEqual(summary["by_benchmark_method"]["RPEval"]["q"]["scorable/match"],2)
            self.assertEqual(summary["all_methods_all_required_fields_scorable_tasks"],{"RPEval":1})
            put(self.private/"scores"/path,{"row":row,"bindings":gs,"delivery_sha256":"stale"})
            with self.assertRaises(ValueError):
                tool.run("scores")

    def test_exact_names_not_just_count(self):
        p=self.private/"deliveries"
        wanted=[("a","m"),("b","m")]
        put(p/(sha(["a","m"])+".json"),{})
        self.assertEqual(len(exact_file_set(p,wanted,complete=False)),1)
        put(p/"unrelated.json",{})
        with self.assertRaises(ValueError):
            exact_file_set(p,wanted)

    def test_replay_checks_rendered_answer_scores_and_stage_bindings(self):
        _,wp,_=self.physical("SharedActor",self.wire)
        stage="grade/detail/detail"
        _,gp,_=self.physical(stage,self.grade_wire,answer="1/1")
        gen={"Writer":self.bind("Writer",self.wire,wp)}
        scores={stage:self.bind(stage,self.grade_wire,gp)}
        delivery={"uid":"a","method":"m","input":sha(["public task",[]]),"registration":sha(self.reg),
                  "bindings":gen,"status":"OK","answer":"rendered draft"}
        row={"uid":"a","method":"m","actor_status":"OK","answer":"rendered draft","match":"1/1"}
        result={"delivery_sha256":sha(delivery),"bindings":scores,"row":row}
        def generate(ask):
            return {"status":"OK","answer":"rendered "+ask("Writer",self.wire)["answer"]}
        def grade(postrender,ask):
            wire={"messages":[{"role":"user","content":"native: "+postrender["answer"]}]}
            return {**row,"match":ask(stage,wire)["answer"]}
        params=(self.reg,self.repo,self.private,role)
        verify_delivery(delivery,self.card,"m",*params,generate)
        verify_score(result,delivery,*params,grade)
        for bad in (dict(delivery,registration="foreign"),dict(delivery,answer="draft"),
                    dict(delivery,bindings={**gen,"extra":gen["Writer"]})):
            with self.assertRaises(ValueError):
                verify_delivery(bad,self.card,"m",*params,generate)
        for bad in (dict(result,delivery_sha256="foreign"),dict(result,row=dict(row,match="0/1"))):
            with self.assertRaises(ValueError):
                verify_score(bad,delivery,*params,grade)
        changed=deepcopy(result)
        changed["bindings"][stage]["receipt_id"]="../elsewhere"
        with self.assertRaises(ValueError):
            verify_score(changed,delivery,*params,grade)
        put(wp.with_name("response.json"),{"answer":"changed"})
        with self.assertRaises(ValueError):
            verify_delivery(delivery,self.card,"m",*params,generate)


if __name__=="__main__":
    unittest.main()
