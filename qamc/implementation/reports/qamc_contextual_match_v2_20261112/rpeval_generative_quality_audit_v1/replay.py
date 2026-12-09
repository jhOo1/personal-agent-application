"""Audit the eight RPEval response metrics from unchanged development drafts."""
import argparse
import ast
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
import subprocess
from runpy import run_path

BASE = Path(__file__).resolve().parent.parent
STUDY = BASE / "integrated_fresh_rpeval_v1"
sys.path.insert(0, str(STUDY))
helpers = run_path(str(STUDY / "blind_behavior_packets.py"))
digest, read = helpers["digest"], helpers["read"]
MARK = helpers["ANSWER_MARK"]
MODEL = "qwen3.8-flash"
AUTHOR_COMMIT = "0f8bce80a03e6b86426485264b14ae7de49cc8f9"
FIELDS = ("Judge", "FB", "UPB", "RII", "LF", "VG")
TRACKS = {
    "DetailedJudge": ("match", "full_match", ("Judge", "OPB", "UPB", "RII", "FM", "VG")),
    "Figure14Judge": ("MICRO", "MACRO", FIELDS),
}
TIMELINE = {
    "integrated_fresh_rpeval_v1": ("QAMC", "RP"),
    "rpe_memadapter_fresh_external_v1": ("MEMADAPTER",),
    "rpe_des2gen_matched_external_v1": ("DES2GEN_FULL",),
}


def answer_slot(frame, wire):
    template = frame["messages"][1]["content"]
    assert template.count(MARK) == 1
    prefix, suffix = template.split(MARK)
    actual = wire["messages"][1]["content"]
    assert actual.startswith(prefix) and actual.endswith(suffix)
    answer = actual[len(prefix):len(actual) - len(suffix)]
    assert answer.strip() and MARK not in answer
    assert wire == dict(frame, model=MODEL, messages=[
        *frame["messages"][:1], dict(frame["messages"][1], content=prefix + answer + suffix)
    ])
    return answer


def grade(text, track, positions, author_parse=None):
    micro, macro, keys = TRACKS[track]
    start = text.index("{")
    doc = json.JSONDecoder().raw_decode(text[start:])[0]
    if author_parse is not None:
        assert author_parse(text) == doc
    match = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", doc[micro])
    assert match is not None
    count, denominator = map(int, match.groups())
    assert 0 <= count <= denominator == positions
    assert type(doc[macro]) is bool and doc[macro] == (count == positions)
    for key in keys:
        if key in doc:
            assert type(doc[key]) is int and 0 <= doc[key] <= 5
    return dict(Micro=count, Macro=int(doc[macro]), **{
        f: doc.get(k) for f, k in zip(FIELDS, keys, strict=True)
    })


def author_assets(checkout):
    assert subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True
    ).strip() == AUTHOR_COMMIT
    files = ("generation_task/eval_multi.py", "prompts_715.py",
             "prompts/prompts_715.py", "utils/utils.py")
    sources = {
        name: subprocess.check_output(["git", "-C", str(checkout), "show", f"HEAD:{name}"],
                                      text=True)
        for name in files
    }
    assert "from prompts_715 import LLM_judge_multiple_template" in sources[files[0]]
    assert 'default="openai_41"' in sources[files[0]]
    assert "Return JSON scores for OPB, UPB, RII, FM, VG, and Judge" in sources[files[1]]
    parser, = (node for node in ast.parse(sources[files[3]]).body
               if isinstance(node, ast.FunctionDef) and node.name == "safe_parse_json")
    namespace = dict(json=json, re=re)
    exec(compile(ast.Module(body=[parser], type_ignores=[]), files[3], "exec"), namespace)
    rubric, = (ast.literal_eval(node.value) for node in ast.parse(sources[files[2]]).body
               if isinstance(node, ast.Assign)
               and any(getattr(t, "id", None) == "LLM_judge_multiple_prompt" for t in node.targets))
    parts = re.split(r"\{(?:persona|question|reply|intent|intent_type)\}", rubric)
    pattern = re.compile("(.*?)".join(re.escape(p.replace("{{", "{").replace("}}", "}"))
                                     for p in parts), re.DOTALL)
    return pattern, namespace["safe_parse_json"]


def fresh_grades(research, author=None):
    run, binding, all_cards = helpers["development_run"](research)
    root, service = run.parent, binding["service"]
    cards = {uid: all_cards[uid] for uid, _ in binding["cases"]}
    assert binding["cases"] == [[uid, digest(card)] for uid, card in cards.items()]
    assert len({card["group"] for card in cards.values()}) == len(cards) == 35
    assert all(c["domain"] == "RPEval" for c in cards.values())
    if author:
        for card in cards.values():
            text = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
            match = author[0].fullmatch(text)
            assert match and match[3] == MARK and match[4] == match[5]
    grades = {track: defaultdict(dict) for track in TRACKS}
    answers = {}
    writer_paths = helpers["terminal_writer_receipts"](run, cards)
    writer_paths.update({
        (r["unit"]["root_id"], "MEMADAPTER"): path
        for path in (root / "rpe_memadapter_fresh_external_v1/Stage3/visible").glob("*/record.json")
        for r in (read(path),)
    })
    for name, methods in TIMELINE.items():
        area = root / name
        pin = read(area / "private/FROZEN.json")
        assert pin["service"] == service
        if name == "rpe_memadapter_fresh_external_v1":
            assert pin["predecessor"] == digest(binding)
        if name == "rpe_des2gen_matched_external_v1":
            assert pin["cases"] == digest(binding["cases"])
        settled = read(area / "private/RESULT.json")["rows"]
        expected = None if methods == ("MEMADAPTER",) else dict(zip(cards, settled, strict=True))
        if expected is not None:
            assert all(expected[u]["positions"] == c["positions"] for u, c in cards.items())
        for track in TRACKS:
            wanted = {(uid, arm): expected[uid]["scores"][track][
                ("QAMC", "RP", methods[-1]).index(arm)] if expected is not None else None
                for uid in cards for arm in methods}
            observed = set()
            archive = area / "private" / f"{track}_ARCHIVE.json"
            assert not archive.exists() or not read(archive)
            for path in (area / track / "visible").glob("*/record.json"):
                rec = read(path)
                uid, arm = key = rec["unit"]["root_id"], rec["unit"]["method"]
                assert key in wanted and key not in observed
                observed.add(key)
                wire = helpers["verified_wire"](path, service)
                response = read(path.with_name("response.json"))
                assert rec["returned_models"] == [MODEL] and response["model"] == MODEL
                answer = answer_slot(cards[uid]["score_frames"][track], wire)
                if arm == "DES2GEN_FULL":
                    assert [track, uid, digest(wire)] in pin["exact_grades"]
                else:
                    writer = writer_paths[key]
                    assert helpers["verified_wire"](writer, service)["model"] == MODEL
                    writer_answer = read(writer.with_name("response.json"))["answer"]
                    assert answer == (writer_answer.strip() if arm == "MEMADAPTER" else writer_answer)
                assert answers.setdefault(key, answer) == answer
                result = grade(response["answer"], track, cards[uid]["positions"],
                               author[1] if author and track == "DetailedJudge" else None)
                if expected is not None:
                    assert result["Micro"] == wanted[key]
                grades[track][uid][arm] = result
            if expected is not None:
                assert observed == {key for key, score in wanted.items() if score is not None}
            else:
                # The MemAdapter export is anonymous and sorted by score signature.
                assert observed == wanted.keys()
                actual = sorted((c["positions"], c["stratum"],
                                 [grades[track][uid][arm]["Micro"] for arm in ("QAMC", "RP", "MEMADAPTER")])
                                for uid, c in cards.items())
                assert actual == sorted((r["positions"], r["stratum"], r["scores"][track]) for r in settled)
    return cards, grades, answers


def summarize(cards, grades, methods):
    fields = ("Micro", "Macro", *FIELDS)
    active = [uid for uid in cards if all(a in grades.get(uid, {}) for a in methods)]
    assert active
    complete = [u for u in active if all(grades[u][a][f] is not None for a in methods for f in fields)]
    row = dict(assigned=len(cards), assigned_positions=sum(c["positions"] for c in cards.values()),
               answer_common=len(active), complete_all=len(complete), methods=methods)
    row["missing_answer"] = {a: sum(a not in grades.get(u, {}) for u in cards) for a in methods}
    for label, roster in (("fieldwise", active), ("complete_case", complete)):
        values = {}
        for field in fields:
            present = [u for u in roster if all(grades[u][a][field] is not None for a in methods)]
            values[field] = dict(
                tasks=len(present), denominator=(sum(cards[u]["positions"] for u in present)
                                                 if field == "Micro" else len(present)),
                totals={a: sum(grades[u][a][field] for u in present) for a in methods})
        row[label] = values

    row["invalid_or_missing_fields"] = {
        a: {f: sum(grades[u][a][f] is None for u in active) for f in FIELDS} for a in methods
    }
    row["error_prevalence"] = {
        a: {f: dict(nonzero=sum(grades[u][a][f] > 0 for u in active),
                    severity_at_least_2=sum(grades[u][a][f] >= 2 for u in active))
            for f in FIELDS[1:]} for a in methods
    }
    row["all_present_answers_judge_diff_bounds"] = {}
    row["judge_pairwise"] = {}
    for opponent in methods[1:]:
        pairs = [(grades[u][methods[0]]["Judge"], grades[u][opponent]["Judge"]) for u in active]
        lower = sum((x if x is not None else 0) - (y if y is not None else 5) for x, y in pairs)
        upper = sum((x if x is not None else 5) - (y if y is not None else 0) for x, y in pairs)
        paired = [(x, y) for x, y in pairs if x is not None and y is not None]
        row["all_present_answers_judge_diff_bounds"][opponent] = [lower, upper]
        row["judge_pairwise"][opponent] = dict(tasks=len(paired), totals=[sum(x) for x in zip(*paired)],
                                               wins=sum(x < y for x, y in paired),
                                               losses=sum(x > y for x, y in paired))
    row["strata"] = {}
    for name in sorted({c["stratum"] for c in cards.values()}):
        subset = [u for u in active if cards[u]["stratum"] == name]
        row["strata"][name] = dict(tasks=len(subset), metrics={
            f: {a: sum(grades[u][a][f] for u in subset) for a in methods} for f in ("Micro", "Macro", *FIELDS[1:])
        })
    return row


def build(research, author=None):
    cards, grades, _ = fresh_grades(research, author)
    methods = tuple(a for arms in TIMELINE.values() for a in arms)
    return {track: {name: summarize(cards, table, arms) for name, arms in (
        ("paper_triple", methods[:3]), ("with_Des2Gen", methods))}
        for track, table in grades.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    parser.add_argument("--author-checkout", type=Path)
    args = parser.parse_args()
    author = author_assets(args.author_checkout) if args.author_checkout else None
    print(json.dumps(build(args.research_checkout.resolve(), author), indent=2, sort_keys=True))
