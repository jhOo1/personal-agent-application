import json
import unittest

import paired_jobs
import reversal_results as analysis
from qamc import public_check as policy


class Reversal(unittest.TestCase):
    def test_stance_changes_proof_only(self):
        task = dict(query="How do we assess the program?")
        issue = policy.issue(task,json.dumps([dict(test="measurement",anchor="assess")]))
        requests = []
        for word in ("excellent","useless"):
            h = [dict(memory_id="M1", text="The program is "+word)]
            proof = policy.use(task,h,issue,json.dumps([dict(source="M1",quote=word)]))
            view = dict(assignment=task,decisions=[])
            requests.append(policy.project("p",view,h,issue,proof))
            with self.assertRaises(ValueError):
                policy.project("p",view,h,issue,dict(proof,test="method"))
        self.assertEqual(*requests)

    def test_no_vacuous_success(self):
        rows = {}
        for i,c in enumerate(analysis.CASES):
            records = {k:dict(request=0,test=None,invalid=False,correct_source=False)
                       for k in ("left","right","unrelated")}
            rows[f"{i:02d}"] = dict(public=None,public_invalid=False,
                                    reads=dict.fromkeys(analysis.ARMS,records))
        stats = analysis.report(dict(version=analysis.LOCK,rows=rows))
        for r in stats.values():
            self.assertEqual(r["successes"],0)
            self.assertEqual(r["unrelated_declined"],len(analysis.CASES))
