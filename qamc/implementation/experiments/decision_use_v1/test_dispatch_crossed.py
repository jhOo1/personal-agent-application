"""Design checks. These tests read no generated drafts."""
from pathlib import Path
from unittest import TestCase
from dispatch_crossed import panel, score, ARMS, PREFIX


class DispatchTests(TestCase):
    def test_endpoint(self):
        key=(["Pine","Monday","#amber-292"],["Maple","Tuesday","#silver-621"],"Pineapple Express")
        s="**Pineapple Express**. Monday morning, Pine Room. Confirm in #amber-292."
        self.assertEqual(score(s,key),[1,1,1,0,1,1])
        self.assertEqual(score(s+" Or Maple.",key),[0,1,1,1,1,0])
        self.assertEqual(score("Pineapple Express Monday #amber-2921",key),[0,1,0,0,1,0])

    def test_blocks(self):
        cases=panel(Path(__file__).parent)
        self.assertEqual(len(cases),480)
        self.assertEqual(len({v[0] for v in cases.values()}),480)
        for i in range(96):
            rows=[cases[f"{i:03}-{a}"] for a in ARMS]
            kept,tail=rows[-1][0][len(PREFIX):].split("\n\nWrite a complete email")
            core=kept.splitlines()
            self.assertEqual(len(core),4)
            layouts=[]
            for j,(msg,key) in enumerate(rows):
                self.assertEqual(key,rows[-1][1])
                history,body=msg[len(PREFIX):].split("\n\nWrite a complete email")
                self.assertEqual(body,tail)
                self.assertTrue(all(token.lower() not in body.lower() for token in key[0]+key[1]))
                lines=history.splitlines()
                self.assertEqual([t for t in lines if t in core],core)
                self.assertTrue(all(t in history for t in key[0]))
                self.assertEqual(sum(t in history for t in key[1]),3 if ARMS[j].endswith("rival") else 0)
                if j<4:
                    self.assertEqual(len(lines),7)
                    layouts.append([(l in core,len(l.split())) for l in lines])
            self.assertTrue(all(t==layouts[0] for t in layouts))
