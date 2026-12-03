import json
import unittest
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import readers


class ReaderScheduleTest(unittest.TestCase):
    task = {"query":"Help organize my notes.","current_context":"","facts":[]}
    sources = [{"memory_id":"x","text":"I prefer tabs."}]

    def run_task(self, first, answers, sources=None):
        stages = []
        def ranking(order):
            return {"rankings":[{"memory_id":"x","order":order}]}
        def exchange(stage, wire):
            stages.append(stage)
            if stage == "ExtensionRoute":
                answer = {"active":["influence"]}
            elif stage == "PacketPreparation":
                answer = {"influence":ranking("CAB")}
            elif stage == "ExtensionPlan":
                answer = {"deliverable":"Notes", "requirements":[], "open_decisions":[], "delivery_checks":[]}
            elif stage == "Writer":
                if sources is None:
                    packet = json.loads(wire["messages"][1]["content"])
                    self.assertEqual(packet["task_expert"]["deliverable"],"Notes")
                return {"status":"OK","answer":"A finished answer."}
            else:
                raw = answers[stage]
                if isinstance(raw,dict):
                    return raw
                answer = ranking(raw)
            return {"status":"OK","answer":json.dumps(answer)}
        result = readers.generate(self.task,self.sources if sources is None else sources,exchange,first=first)
        return stages,result

    def test_reader_verdicts_and_receipt_failures(self):
        bad = {"status":"FAILED_DELIVERY_UNKNOWN","answer":None}
        for first, second in (("IPE","MLE"),("MLE","IPE")):
            cases = [(("CAB",None),"KEEP","OK",1),
                     (("ABC","CAB"),"KEEP","OK",2),(("ABC","BAC"),"CLOSE","OK",2),
                     ((bad,None),"MISSING",bad["status"],1),
                     (("CC",None),"MISSING","INVALID_FULL_RANK",1),
                     (({"status":"OK","answer":""},None),"MISSING","INVALID_FULL_RANK",1),
                     (("ABC",bad),"MISSING",bad["status"],2),
                     (("ABC","B"),"MISSING","INVALID_FULL_RANK",2)]
            for responses, action, status, count in cases:
                with self.subTest(first=first,responses=responses):
                    stages,res = self.run_task(first,dict(zip((first,second),responses)))
                    expected = ["ExtensionRoute","PacketPreparation",first]
                    if count == 2:
                        expected.append(second)
                    if action != "MISSING":
                        expected.extend(["ExtensionPlan","Writer"])
                    self.assertEqual(stages,expected)
                    self.assertEqual((res["action"],res["status"]),(action,status))
                    self.assertEqual(set(res["statuses"]),set(stages))
                    self.assertEqual(res["answer"],None if action=="MISSING" else "A finished answer.")

    def test_json_line_entry(self):
        cmd = [sys.executable,"-B",str(Path(__file__).with_name("serve_readers.py"))]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
            with proc.stdin, proc.stdout:
                proc.stdin.write(json.dumps({"task":self.task,"sources":[]})+"\n")
                proc.stdin.flush()
                for expected, answer in (("ExtensionRoute",'{"active":[]}'),("Writer","Finished.")):
                    msg = json.loads(proc.stdout.readline())
                    self.assertEqual(msg["stage"],expected)
                    wire = {"stage":expected,"request_sha256":msg["request_sha256"],"status":"OK","answer":answer}
                    proc.stdin.write(json.dumps(wire)+"\n")
                    proc.stdin.flush()
                result = json.loads(proc.stdout.readline())["result"]
            self.assertEqual(proc.wait(timeout=10),0)
            self.assertEqual((result["action"],result["answer"]),("EMPTY_NATIVE","Finished."))

    def test_no_history_and_concurrent_order(self):
        self.assertEqual(self.run_task("IPE",{},[])[0],["ExtensionRoute","Writer"])
        def run(first):
            second = "MLE" if first == "IPE" else "IPE"
            return self.run_task(first,{first:"CAB",second:"ABC"})[0][2]
        with ThreadPoolExecutor(max_workers=8) as pool:
            order = ["IPE","MLE"]*8
            self.assertEqual(list(pool.map(run,order)),order)
        self.assertEqual(readers.deferred.READERS,("IPE","MLE"))


if __name__ == "__main__":
    unittest.main()
