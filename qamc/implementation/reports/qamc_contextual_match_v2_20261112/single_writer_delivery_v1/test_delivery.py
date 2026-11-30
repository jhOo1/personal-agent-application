"""Offline checks of the renderer, using synthetic replies only."""
import unittest

from delivery import DeliveryError, parse


def packet(references="@meal\n@action", body="Choose tofu or chicken."):
    return (
        f"<DECISION meal>\n{body}\n</DECISION>\n"
        "<TEXT action>\nAsk about shared preparation equipment.\n</TEXT>\n"
        f"<DELIVERY>\n{references}\n</DELIVERY>"
    )


class DeliveryTest(unittest.TestCase):
    def test_open_authorship_and_reference_binding(self):
        supplied = "A complete choice: tofu with mushrooms or chicken with rice."
        compiled = parse(packet("@meal\n@action\n@meal",supplied))
        expected = f"{supplied}\n\nAsk about shared preparation equipment.\n\n{supplied}"
        self.assertEqual(compiled.render(),expected)

    def test_multiple_independent_decisions(self):
        reply = packet().replace("<TEXT action>", "<DECISION action>").replace("</TEXT>","</DECISION>")
        self.assertEqual([b.kind for b in parse(reply).blocks],["DECISION","DECISION"])

    def test_structural_failures_preserved(self):
        bad_packets = [
            packet("@new\n@action"), packet("@meal"), packet("@meal\nUse fish\n@action"),
            packet()+"\nAdditional recommendation", packet(body=""),
            packet().replace("<TEXT action>","<TEXT meal>"),
            packet().replace("<TEXT action>","<DECISION action>"),
            packet().replace("<DECISION meal>","hidden notes\n<DECISION meal>"),
        ]
        for reply in bad_packets:
            with self.subTest(reply=reply), self.assertRaises(DeliveryError):
                parse(reply)

    def test_valid_syntax_does_not_guarantee_semantic_applicability(self):
        value = "Choose salmon for one option and avoid seafood."
        self.assertIn(value,parse(packet(body=value)).render())


if __name__ == "__main__":
    unittest.main()
