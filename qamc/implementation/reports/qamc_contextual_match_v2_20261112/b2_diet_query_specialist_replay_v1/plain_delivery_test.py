import json
import unittest
from plain_delivery import plain_text

class PlainDeliveryTest(unittest.TestCase):
    def test_decode_once(self):
        text = 'Dear reader,\n\n“你好”\n'
        self.assertEqual(plain_text(json.dumps(dict(final_text=text))), text)
        nested = json.dumps(dict(final_text=text))
        self.assertEqual(plain_text(json.dumps(dict(final_text=nested))), nested)

    def test_preserve_ambiguous_and_invalid(self):
        for raw in ('{"final_text":"a","final_text":"b"}','{"final_text":"a","sources":[]}',
                    '{"final_text":null}','{"final_text":""}', '{"final_text":"  "}',
                    '{"final_text":{}}','{"final_text":"a"} trailing','{"other":"a"}',
                    'Dear reader,','["final_text","a"]','{}'):
            with self.subTest(raw=raw):
                self.assertEqual(plain_text(raw),raw)
