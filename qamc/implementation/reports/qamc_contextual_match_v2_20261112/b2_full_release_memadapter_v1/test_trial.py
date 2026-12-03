"""Exercise the new single-memory branch without opening a network connection."""
import json
import unittest
from trial import generate, iter_release_cards, sha


class SingleRelease(unittest.TestCase):
    def test_all_single_inputs_and_no_repair(self):
        cards = [c for c in iter_release_cards("rpeval") if c["track"].endswith("/single")]
        self.assertEqual(len(cards), 300)
        for card in cards:
            memory, = card["sources"]
            mid = memory["memory_id"]
            text = {"MemInduction": json.dumps({"memory_boundary_cards": [{
                       "memory_id": mid, "core_meaning": "Example", "key_factors": ["Context"],
                       "conditional_use_rules": ["Check"], "boundary_summary": "Check context."}]}),
                    "MemReflection": json.dumps({"memory_use_instructions": [{
                       "memory_id": mid, "use_instruction": "Check the task.", "rationale": "Example."}]}),
                    "MemGeneration": "  local answer  "}
            called = []
            def ask(stage, wire):
                called.append(stage)
                self.assertEqual((wire["model"], wire["temperature"], wire["max_tokens"]), ("qwen3.8-flash", 0, 8192))
                return {"status": "OK", "request_sha256": sha(wire), "answer": text[stage]}
            self.assertEqual(generate(card["task"], card["sources"], ask), ("OK", "local answer"))
            self.assertEqual(called, list(text))
        text["MemReflection"] = "{}"
        called.clear()
        self.assertEqual(generate(card["task"], card["sources"], ask), ("INVALID_STAGE2_CONTRACT", None))
        self.assertEqual(called, ["MemInduction", "MemReflection"])


if __name__ == "__main__":
    unittest.main()
