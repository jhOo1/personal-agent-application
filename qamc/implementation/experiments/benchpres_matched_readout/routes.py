"""Offline certificate for the route and attribute counts of each public profile."""
import ast
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from matched import GRID


ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "reports/qamc_contextual_match_v2_20261112"
GRID_SHA256 = "6ba990ea92687c031928d3aecc991d2d2db8f5b5e9a2caa3081ca951831486d8"


def router():
    """Load only pure routing code, skipping unrelated online and tokenizer imports."""
    folder = BASE / "b2_diet_query_specialist_replay_v1"
    env = run_path(str(BASE / "integrated_candidate_v1/integrated_routing.py"))
    env.update(run_path(str(folder / "correspondence_predicate.py")))
    env.update(run_path(str(BASE / "correspondence_selector_shortcut_v1/correspondence_compiler.py")))
    source = folder / "serve_compiled_letter.py"
    body = [node for node in ast.parse(source.read_bytes()).body
            if (isinstance(node, ast.FunctionDef) and node.name == "compiled_request")
            or (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "GUIDANCE")]
    assert len(body) == 2
    exec(compile(ast.Module(body=body, type_ignores=[]), str(source), "exec"), env)
    return env


def check_grid(rows):
    """Run the original router on prompt text only. Labels enter after routing."""
    assert __debug__ and len(rows) == 390
    raw = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    assert sha256(raw).hexdigest() == GRID_SHA256
    sys.path.insert(0, str(ROOT / "src"))
    from qamc.pa.adapters import benchpres_public

    env = router()
    grid = defaultdict(dict)
    for prompt, attrs, labels in rows:
        profile, question = prompt.split("\n\nWrite a complete message to recipient")
        public = benchpres_public(prompt, "")
        task = dict(query=public.query, current_context=public.current_context,
                    facts=list(public.fixed_facts))
        sources = [dict(memory_id=m.memory_id, text=m.text) for m in public.memories]
        assert env["route"](task) == "correspondence"
        assert env["adapt"](public.query, {}) == {}
        wire = env["compiled_request"](task, sources, profile)
        route = env["writer_path"](wire, [s["text"] for s in sources])
        assert route in {"compiled", "gate"}
        assert len(attrs) == len(labels) == 5 and question not in grid[profile]
        nonbold = sum(v and "bold text" not in attr.lower() for v, attr in zip(labels, attrs))
        grid[profile][question] = (route == "compiled", sum(labels), nonbold)
    assert len(grid) == 10 and len({frozenset(q) for q in grid.values()}) == 1
    result = Counter()
    for questions in grid.values():
        assert len(questions) == 39
        signature, = set(questions.values())
        result[signature] += 1
    assert result == GRID
    return result


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    print(check_grid(json.load(sys.stdin)))
