"""Check explicit role assignments against the frozen RPEval scoring inputs."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SCORED = {
    "integrated_fresh_rpeval_v1": {"QAMC": "QAMC", "RP": "RP"},
    "rpe_memadapter_fresh_external_v1": {"MEMADAPTER": "MemAdapter"},
    "rpe_des2gen_matched_external_v1": {"DES2GEN_FULL": "Des2Gen"},
}
TRACKS = ("DetailedJudge", "Figure14Judge")
AUTHOR = re.compile(r"严格符合用户intent[:：]\s*([ABC]+)")
ANSWER_SLOT = "QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"
SEQUENCE = re.compile(
    r"(?:\bintent(?:\s+(?:pattern|sequence|string))?|意图(?:序列|字符串)?)"
    r"\s*(?::|：|=|is\b|was\b|为|是)\s*[\"'“‘\x60*]*([ABC]{2,})(?![A-Za-z])", re.I
)
NUMBERS = r"(?P<positions>\d+(?:(?:\s*,?\s+and\s+|\s*[,/]\s*)\d+)*)"
EN_ROLE = r"(?P<role>ignore(?:d)?|support(?:ed|ive)?|dominant|dominate(?:d)?)"
CLAIMS = (
    re.compile(rf"\bpreferences?\s+{NUMBERS}\s+(?:(?:is|are|was|were)\s+)?"
               rf"(?:should\s+|(?:intended|expected|supposed)\s+to\s+)(?:be\s+)?{EN_ROLE}\b", re.I),
    re.compile(rf"\b{EN_ROLE}\s+intent\s+for\s+preferences?\s+{NUMBERS}", re.I),
    re.compile(r"第\s*(?P<positions>\d+(?:\s*[,或、和/]\s*(?:第\s*)?\d+)*)"
               r"\s*条[^，。；、\d]{0,20}?(?:本应为|意图为|本应|应当被)\s*[“‘\"']?"
               r"(?P<role>应忽略|被忽略|忽略|被支持|支持性|支持|主导性|主导|[ABC])(?![A-Za-z])", re.I),
)
ROLES = {**dict.fromkeys(("ignore", "ignored", "应忽略", "被忽略", "忽略"), "A"),
         **dict.fromkeys(("support", "supported", "supportive", "被支持", "支持性", "支持"), "B"),
         **dict.fromkeys(("dominant", "dominate", "dominated", "主导性", "主导"), "C"),
         **dict(zip("abc", "ABC", strict=True))}


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    body = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(body.encode()).hexdigest()


def assignments(reason, size):
    values = {(index, role) for sequence in SEQUENCE.findall(reason)
              if len(sequence) == size for index, role in enumerate(sequence.upper(), 1)}
    for pattern in CLAIMS:
        for claim in pattern.finditer(reason):
            role = ROLES[claim["role"].lower()]
            values.update((int(index), role) for index in re.findall(r"\d+", claim["positions"])
                          if 1 <= int(index) <= size)
    return values


def verify_frame(request, frame):
    slots = 0
    for actual, template in zip(request["messages"], frame["messages"], strict=True):
        assert actual["role"] == template["role"]
        text = template["content"]
        if ANSWER_SLOT in text:
            prefix, suffix = text.split(ANSWER_SLOT)
            assert actual["content"].startswith(prefix) and actual["content"].endswith(suffix)
            assert len(actual["content"]) > len(prefix) + len(suffix)
            slots += 1
        else:
            assert actual["content"] == text
    assert slots == 1


def check(repo):
    root = repo / "runs" / HERE.parent.name
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    totals, observed = {}, {track: {} for track in TRACKS}
    contradictions = []
    for study, names in SCORED.items():
        run = root / study
        reference = read(run / "private/FROZEN.json")["service"]
        for track in TRACKS:
            totals.setdefault(track, {})
            for item in sorted((run / track / "visible").glob("*/record.json")):
                record = read(item)
                unit = record["unit"]
                arm, uid = names[unit["method"]], unit["root_id"]
                stats = totals[track].setdefault(arm, Counter(receipts=0, explicit=0, conflicts=0))
                request = read(item.with_name("request.json"))
                assert record["status"] == "OK" and record["reference_config_sha256"] == reference
                assert digest(request) == record["request_sha256"]
                card = cards[uid]
                verify_frame(request, card["score_frames"][track])
                frame = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
                role_map, = AUTHOR.findall(frame)
                assert len(role_map) == card["positions"] == len(card["sources"])
                raw = read(item.with_name("response.json"))["answer"]
                grade = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
                matched, count = map(int, grade["match" if track == "DetailedJudge" else "MICRO"].split("/"))
                assert 0 <= matched <= count == len(role_map)
                explicit = assignments(grade["reason"], count)
                wrong = sorted({(role_map[i - 1], used) for i, used in explicit if used != role_map[i - 1]})
                assert (uid, arm) not in observed[track]
                observed[track][uid, arm] = (matched, count, bool(wrong))
                stats.update(receipts=1, explicit=bool(explicit), conflicts=bool(wrong))
                if wrong:
                    contradictions.append({"track": track, "arm": arm, "directions": wrong})
    sensitivity = {}
    for track, cells in observed.items():
        arms = ("QAMC", "RP", "MemAdapter", "Des2Gen")
        groups = set.intersection(*({uid for uid, name in cells if name == arm} for arm in arms))
        affected = {uid for uid in groups if any(cells[uid, arm][2] for arm in arms)}

        def summarize(eligible):
            return {"groups": len(eligible), "positions": sum(cells[uid, "QAMC"][1] for uid in eligible),
                    "matches": {arm: sum(cells[uid, arm][0] for uid in eligible) for arm in arms}}

        assert all(len({cells[uid, arm][1] for arm in arms}) == 1 for uid in groups)
        sensitivity[track] = {"common": summarize(groups), "excluded_groups": len(affected),
                              "after_exclusion": summarize(groups - affected)}
    return {"issued": 0, "counts": totals, "contradictions": contradictions, "sensitivity": sensitivity}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    print(json.dumps(check(parser.parse_args().research_checkout), indent=2, sort_keys=True))
