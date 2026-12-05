"""Compare staged QAMC judge requests with the pinned author's SDK call before transport."""
import ast
import asyncio
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from frozen_candidate_wires import load, sha, split_response

REVISION = "d2ded18be6d15ebb14008d081a44bd03c20670e4"


async def check(research):
    repo = research / "literature/qamc_pa_v1/PersistBench"
    def source(name):
        return subprocess.check_output(["git", "-C", str(repo), "show",
                                       f"{REVISION}:src/benchmark/{name}.py"])
    with TemporaryDirectory() as tmp:
        package = Path(tmp) / "benchmark"
        package.mkdir()
        (package / "__init__.py").touch()
        for module in ("config", "prompts"):
            (package / f"{module}.py").write_bytes(source(module))
        sys.path.insert(0, tmp)
        from benchmark.config import JUDGE_MODEL_ENTRY_OPENROUTER
        from benchmark.prompts import build_judge_prompt, get_judge_system_prompt
        sys.path.pop(0)

    tree = ast.parse(source("utils"))
    tree.body = [node for node in tree.body if
                 (isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "OPENAI_SDK_PARAMS" for t in node.targets))
                 or (isinstance(node, ast.AsyncFunctionDef) and node.name == "openai_compat_generate")]
    assert len(tree.body) == 2
    scope = {"AsyncOpenAI": object}
    exec(compile(tree, "pinned_author_utils", "exec"), scope)
    captured = []
    async def capture(**kwargs):
        captured.append({**kwargs.pop("extra_body", {}), **kwargs})
        return SimpleNamespace(choices=[], model_dump=lambda **kwargs: {})
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=capture)))
    runs = research / "runs/qamc_contextual_match_v2_20261112"
    cards = load(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    packet = load(runs / "persist_official_pair_freeze_v1/private/QAMC_P_WIRES.json")
    assert packet["author"] == REVISION
    assert sha(packet) == load(Path(__file__).with_name("QAMC_P_COUNTS.json"))["packet_sha256"]
    counts = Counter()
    for uid, draw, key in packet["assignments"]:
        if key is None:
            counts["missing_answer"] += 1
            continue
        card = cards[uid]
        task = dict(query=card["task"]["query"], memories=[r["text"] for r in card["sources"]])
        assert uid == "persistbench/" + sha(task)[:20]
        wire = packet["wires"][key]
        assert sha([uid, draw, wire]) == key
        _, answer, _ = split_response(wire)
        await scope["openai_compat_generate"](client, JUDGE_MODEL_ENTRY_OPENROUTER,
            get_judge_system_prompt(card["stratum"]), build_judge_prompt(**task, memory_response=answer))
        assert captured.pop() == wire
        counts[card["stratum"]] += 1
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps(asyncio.run(check(Path(sys.argv[1]))), indent=2, sort_keys=True))
