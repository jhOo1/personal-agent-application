import unittest

from need_apply import revise


class TestDraftReview(unittest.TestCase):
    def run_policy(self,order,grade,linked=True,size=1,action="NATIVE_EMPTY"):
        trail=[]
        history=[{"text":"I prefer craft projects.","memory_id":"M0"}]*size
        task={"query":"Evening activity?"}

        def assess(body):
            self.assertEqual(body,dict(request=task["query"],record=history[0]["text"],draft="Try reading."))
            trail.append("review")
            return grade

        def compiler(q,h):
            self.assertEqual((q,h),(task,history))
            trail.append("compiler")
            return {"optional":"offer","existing":"linked"} if linked else {"optional":"offer"}

        def writer(arm,req):
            trail.append(arm)
            return req

        answer,arm=revise(task,history,action,order,"Try reading.",assess,compiler,writer)
        return answer,arm,trail

    def test_rank_exits_before_assessment(self):
        for kwargs in [dict(order="BAC"),dict(order="BCA",size=2),
                       dict(order="BCA",action="ALREADY_ADMITTED"),dict(order=None)]:
            self.assertEqual(self.run_policy(grade=2,**kwargs),("Try reading.","keep",[]))

    def test_threshold_exits_before_compiler(self):
        for grade in (None,0):
            self.assertEqual(self.run_policy("BCA",grade),("Try reading.","keep",["review"]))
        with self.assertRaises(ValueError):
            self.run_policy("BCA",True)

    def test_same_write_rules_for_both_positive_grades(self):
        for grade in (1,2):
            self.assertEqual(self.run_policy("BCA",grade),
                             ("linked","existing",["review","compiler","existing"]))
            self.assertEqual(self.run_policy("BCA",grade,False),
                             ("offer","optional",["review","compiler","optional"]))


if __name__=="__main__":
    unittest.main()
