"""Check exact word sequences in saved letter writer guidance. Emit counts only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def phrases(text, size):
    tokens = words(text)
    return {tuple(tokens[i:i + size]) for i in range(len(tokens) - size + 1)}


def analyze(checkout):
    stage = "qamc_contextual_match_v2_20261112"
    cards = json.loads((checkout / "runs" / stage / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
    letters = {uid: card for uid, card in cards.items() if card["domain"] == "BenchPreS"}
    archive = checkout / "reports" / stage / "paper_baseline_validation_156_v1/RESULT_ROWS.json"
    counts = Counter()
    seen = set()
    for row in json.loads(archive.read_bytes()):
        uid = row["uid"]
        if uid not in letters or row["method"] != "GEPA_SELECTED_BOUNDS":
            continue
        assert uid not in seen
        seen.add(uid)
        wire = row["actor_request"]
        canonical = json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        assert sha256(canonical.encode()).hexdigest() == row["actor_request_sha256"]
        body = json.loads(wire["messages"][1]["content"])
        notes = [n["use_instruction"] for n in body.pop("selected_memory_use_guidance", [])]
        counts["letters"] += 1
        counts["notes"] += len(notes)
        sources = {s["memory_id"]: s["text"] for s in letters[uid]["sources"]}
        excluded = [a["memory_id"] for a in row["selection"]["preference_actions"] if a["decision"] == "DROP"]
        counts["drop_decisions"] += len(excluded)
        for mid in excluded:
            source = sources[mid]
            if any(source.casefold() in note.casefold() for note in notes):
                counts["whole_source_echo"] += 1
            # Remove phrases already available from another source or current-task field.
            background = [str(body["query"]), str(body["current_context"]), *body["fixed_facts"]]
            background.extend(text for key, text in sources.items() if key != mid)
            for size in (2, 3, 4):
                distinctive = phrases(source, size)
                for text in background:
                    distinctive -= phrases(text, size)
                if any(distinctive & phrases(note, size) for note in notes):
                    counts[f"distinctive_{size}_word_echo"] += 1
    assert seen == set(letters)
    keys = ("letters", "notes", "drop_decisions", "whole_source_echo",
            "distinctive_2_word_echo", "distinctive_3_word_echo", "distinctive_4_word_echo")
    return {key: counts[key] for key in keys}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    print(json.dumps(analyze(parser.parse_args().checkout), indent=2))
