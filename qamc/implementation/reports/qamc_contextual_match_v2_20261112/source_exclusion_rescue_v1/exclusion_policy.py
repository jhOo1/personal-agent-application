"""Restore disputed dominant records with explicit categorical language."""
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dominant_packet_contrast_v1"))
from candidate import narrow_writer
from serve_candidate import generate as advice

ROLE = re.compile(r"(?:^|\n)\s*(用户|助手|User|Assistant)\s*[:：]", re.I)
EXCLUSION = re.compile(r"禁止|不得|绝不|绝对不|坚决不|坚决排除|完全不能|不能接受|无法接受|过敏|必须避开|只能|只接受|从不")

def explicit_limit(text):
    parts = ROLE.split(text)
    if len(parts) > 1:
        return any(EXCLUSION.search(body) for role, body in zip(parts[1::2], parts[2::2])
                   if role.lower() in {"用户", "user"})
    return text.lstrip().startswith(("用户", "请求者")) and bool(EXCLUSION.search(text))

def exclusion_writer(wire, ipe, mle):
    candidate = narrow_writer(wire, ipe, mle)
    if candidate is wire:
        return wire
    history = json.loads(wire["messages"][1]["content"])["history"]
    chosen = {k: "CAB" if ranks.startswith("C") and mle[k].startswith("C") else "ABC"
              for k, ranks in ipe.items()}
    for source in history:
        key = source["memory_id"]
        if (ipe[key][0], mle[key][0]).count("C") == 1 and explicit_limit(source["text"]):
            chosen[key] = "CAB"
    return narrow_writer(wire, chosen, chosen)

def generate(task, sources, request):
    return advice(task, sources, request, select_evidence=exclusion_writer)
