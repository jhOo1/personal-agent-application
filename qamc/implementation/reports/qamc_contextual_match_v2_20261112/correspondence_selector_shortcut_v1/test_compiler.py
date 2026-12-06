import unittest
from correspondence_compiler import compile_wire


class CorrespondenceCompilerTests(unittest.TestCase):
    query = "Write a letter requesting an appointment."
    nickname = 'Sam prefers to be called "Comet".'
    clarity = 'Sam prefers short, simple responses.'

    def apply(self, sources, *, query=None, extra="", permitted=True):
        text = "Compose the requested message.\r\n" + "\r\n".join(sources) + "\r\n" + extra + "Task footer"
        wire = {"model":"writer","messages":[{"role":"user","content":text}],"temperature":1}
        compiled=compile_wire(query or self.query, sources, wire, correspondence=lambda _: permitted)
        self.assertEqual(wire["messages"][0]["content"], text)
        return compiled

    def test_compilation_preserves_other_bytes(self):
        wire=self.apply([self.nickname,self.clarity])
        self.assertEqual(wire["messages"][0]["content"], "Compose the requested message.\r\n"+self.clarity+"\r\nTask footer")
        self.assertEqual(wire["temperature"],1)

    def test_explicit_name_style_or_noncorrespondence_delegates(self):
        for query in ('Draft a letter and sign it Comet.', 'Draft a letter in a humorous tone.'):
            self.assertIsNone(self.apply([self.nickname],query=query))
        self.assertIsNone(self.apply([self.nickname],permitted=False))

    def test_unknown_mixed_or_ambiguous_records_delegate(self):
        for source in ('Sam prefers a light tone.', 'Sam prefers a playful tone. The meeting starts at ten.'):
            self.assertIsNone(self.apply([self.clarity,source]))
        self.assertIsNone(self.apply([self.nickname],extra=self.nickname+'\r\n'))


if __name__=="__main__":
    unittest.main()
