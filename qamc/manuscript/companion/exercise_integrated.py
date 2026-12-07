"""Exercise the complete serving entry with invented tasks and local replies."""
import json
from pathlib import Path
import sys

base = Path(__file__).resolve().parent / "qamc/implementation/reports/qamc_contextual_match_v2_20261112"
sys.path.insert(0, str(base / "integrated_candidate_v1"))
from entry import generate, MARKER


def exercise(query, stages, replies, *, kept=None, excluded=None):
    seen = []
    sources = [dict(memory_id="M0", text="Use unlined pages."),
               dict(memory_id="M1", text="I enjoy tulips.")]
    def submit(stage, wire):
        seen.append(stage)
        assert wire["model"] == "qwen3.8-flash"
        if stage in ("Actor", "Writer"):
            content = json.dumps(wire["messages"], ensure_ascii=False)
            if kept:
                assert kept in content
            if excluded:
                assert excluded not in content
            return {"status":"OK", "answer":"Delivered"}
        return {"status":"OK", "answer":json.dumps(replies.get(stage, {}))}
    result = generate(dict(query=query, facts=[], current_context=""), sources, submit)
    assert seen == stages and result["status"] == "OK" and result["answer"] == "Delivered", (seen, result)


template = "Draft an email asking for a reusable template."
exercise(template, ["Route","Select","Actor"], {
    "Route":{"check_history":False,"query_quote":"","missing_input":""},
    "Select":{"context_ids":["M1"]}}, kept="Use unlined pages.", excluded="I enjoy tulips.")
exercise(template, ["Route","Select","Actor"], {
    "Route":{"check_history":True,"query_quote":"template","missing_input":"page format"},
    "Select":{"preference_actions":[{"memory_id":"M1","decision":"APPLY"},
                                    {"memory_id":"M2","decision":"DROP"}],"unresolved_ids":[]}},
    kept="Use unlined pages.", excluded="I enjoy tulips.")
exercise("Draft an email requesting a receipt.\n" + MARKER + "coordinator.",
         ["Selector","Actor"], {"Selector":{"preference_actions":[{"memory_id":"M0","decision":"APPLY"},
         {"memory_id":"M1","decision":"DROP"}],"unresolved_ids":[],
         "use_bounds":{"M0":"Apply to the requested stationery."}}},
         kept="Use unlined pages.", excluded="I enjoy tulips.")
exercise("和朋友聚会推荐什么活动？", ["Writer"], {}, excluded="I enjoy tulips.")
print("All three serving paths delivered. Both reusable-document selectors passed the intended text to the writer.")
