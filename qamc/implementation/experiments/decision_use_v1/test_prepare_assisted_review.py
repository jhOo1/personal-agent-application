"""Check standalone AI-assisted forms with fictional labels and no private data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from prepare_assisted_review import build, inputs, MODEL


class DraftTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.rows = [
            dict(id=str(i), task="A request", response="</script><b>text</b>",
                 preferences=["short", "formal", "plain", "kind", "concise"],
                 hidden="private-test-only") for i in range(332)
        ]
        self.original = "const cases=" + json.dumps(self.rows) + ",name='qamc-human-A'"
        (self.folder/"review-A.html").write_text(self.original, encoding="utf8")
        self.draft = dict(name="qamc-ai-draft-jh", reviewer="jh", source=MODEL,
                          votes={x["id"]:dict(labels=["4"] + ["Follows"]*5, note="")
                                 for x in reversed(self.rows)})
        self.export()

    def export(self):
        (self.folder/"ai-jh.json").write_text(json.dumps(self.draft), encoding="utf8")

    def test_roundtrip(self):
        self.draft["votes"]["3"]["labels"][3] = ""
        self.draft["votes"]["3"]["note"] = "unclear"
        self.export()
        build(self.folder, "jh")
        page = (self.folder/"review-jh.html").read_text(encoding="utf8")
        self.assertNotIn("private-test-only", page)
        self.assertNotIn("</script><b>", page)
        payload = json.loads(page.split('id="source">',1)[1].split('</script>',1)[0])
        self.assertEqual([x["id"] for x in payload["items"]], [x["id"] for x in self.rows])
        self.assertEqual(payload["items"][3]["note"], "unclear")
        self.assertEqual(payload["items"][0]["response"], self.rows[0]["response"])
        self.assertEqual((self.folder/"review-A.html").read_text(encoding="utf8"), self.original)
        self.draft["votes"]["3"]["labels"][3] = "Follows"
        self.export()
        with self.assertRaises(FileExistsError):
            build(self.folder, "jh")

    def test_no_cross_assignment_or_partial_results(self):
        self.draft["reviewer"] = "lyp"
        self.export()
        with self.assertRaises(ValueError):
            inputs(self.folder, "jh")
        self.draft["reviewer"] = "jh"
        self.draft["votes"].pop("3")
        self.export()
        with self.assertRaises(ValueError):
            inputs(self.folder, "jh")

    def test_invalid_vote(self):
        for s in ["", "0", "6", 4]:
            self.draft["votes"]["9"]["labels"][0] = s
            self.export()
            with self.assertRaises(ValueError):
                inputs(self.folder, "jh")


if __name__ == "__main__":
    unittest.main()
