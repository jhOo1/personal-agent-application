"""Audit what a late writer decision could reuse from the existing Gate packet."""

from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
COMPILER = run_path(str(HERE.parent / "correspondence_selector_shortcut_v1/correspondence_compiler.py"))


def read(path):
    return json.loads(path.read_bytes())


def packet(wire, public):
    system, user = wire["messages"]
    selected = system["content"].rsplit("\n<memories>\n",1)[1].removesuffix("</memories>\n")
    lines = selected.splitlines()
    records = [line[2:] for line in lines if line]
    assert all(line.startswith("- ") for line in lines if line)
    sources = [source["text"] for source in public["memories"]]
    assert [source for source in sources if source in records] == records
    task = json.loads(user["content"])
    guidance = task.pop("selected_memory_use_guidance", [])
    assert [g["memory_position_1_based"] for g in guidance] == list(range(1,len(records)+1))
    assert all(isinstance(g["use_instruction"],str) and g["use_instruction"] for g in guidance)
    assert task == dict(query=public["query"],current_context=public["current_context"],fixed_facts=public["fixed_facts"])
    return records, guidance


def main(repo):
    run = repo/"runs"/HERE.parent.name
    freeze = read(run/HERE.name/"private/FROZEN.json")
    from hashlib import sha256
    def digest(row):
        return sha256(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

    wants = {uid:dict(arms)["full"] for uid,arms in freeze["wires"]}
    repeat = run/"benchpres_repeat_matched_v1"
    cases = {case["uid"]:case for case in read(repeat/"PLAN_PRIVATE.json")["cases"]}
    assert all(not r["independent_confirmation"] for r in cases.values())
    full_wires = {}
    for path in (run/HERE.name/"private/LetterActor_MANIFEST.json",):
        for j in read(path)["units"]:
            uid = j["unit"]["root_id"]
            if j["unit"]["method"] == "full":
                assert digest(j["request"]) == wants[uid] and uid not in full_wires
                full_wires[uid] = j["request"]
    assert full_wires.keys() == wants.keys()
    old = read(run/"gate_packet_writer_transfer_v1/private/FROZEN.json")["cards"]
    counts = Counter()
    profiles = set()
    for uid,wire in full_wires.items():
        case = cases[uid]
        public = read(repo/case["public_path"])
        records, guidance = packet(wire,public)
        counts.update(letters=1,selected_records=len(records),free_text_guidance=len(guidance))
        keep = set()
        for text in records:
            named = COMPILER["PREFERENCE"].fullmatch(" ".join(text.split()))
            if named and COMPILER["KEEP"].fullmatch(named[1]):
                keep.add(text)
        if len(records) == len(keep):
            counts["selected_records_in_existing_compiler_vocabulary"] += 1
            profiles.add(case["analysis_group_id"])
        if not records:
            counts["no_selected_record"] += 1
        if uid in old:
            previous = old[uid]["request"]
            counts["already_crossed_with_concise_writer"] += 1
            counts["same_user_message_in_concise_crossover"] += previous["messages"][1]==wire["messages"][1]
            assert old[uid]["guidance"]==guidance and [r["text"] for r in old[uid]["evidence"]]==records
    counts["profiles_all_records_in_vocabulary"] = len(profiles)
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
