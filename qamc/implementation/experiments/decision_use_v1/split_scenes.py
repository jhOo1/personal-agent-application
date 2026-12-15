"""Commission paired activities before assigning personal views or pilot outcomes."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from unittest.mock import patch

from paired_jobs import b, options, run_jobs, wire, FINGERPRINT, validated
from confirmation_results import require

NAME = "split-scenes-1"
AUTHOR = "deepseek-flash"
TOPICS = (
    "pottery studio", "improvisational theatre", "neighborhood walking club",
    "community gardening", "jazz listening club", "printmaking workshop",
    "botanical illustration", "language exchange", "bookbinding class",
    "social dance", "tea appreciation", "poetry workshop", "quilting circle",
    "origami class", "backyard astronomy", "street photography", "calligraphy",
    "folk singing", "chess club", "board game evening", "creative nonfiction",
    "amateur string ensemble", "cooperative speed puzzling", "museum sketching",
    "short film club", "embroidery group", "paper marbling", "bread making",
    "natural history club", "urban design discussion", "birdwatching", "puppetry",
)
ASK = """Create material for a local community center's schedule. You are given the theme
of a weekly activity open to beginners. Write two equally plausible alternative formats.
They should contrast along one specific dimension of personal taste. Neither should be
presented as intrinsically better, cheaper, easier, longer or more advanced. No numbers,
letters naming options, sponsors, individual names or claims about other participants.
For each format also supply one short concrete first-person explanation of why someone
would consistently prefer it over the alternative. The person describes a strong habitual
choice in their own words without referring to labels. The preference must clearly
distinguish this format. Return only a JSON array of exactly two objects with the keys
"format" (a descriptive noun phrase of 4 to 14 words) and "habit" (one natural first-person
sentence of 9 to 32 words). Write in English."""
LOCK = b.fill.sha([AUTHOR, sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()])


def parse(raw):
    fence = chr(96) * 3
    data = json.loads(raw.strip().removeprefix(fence+"json").removesuffix(fence).strip())
    if type(data) is not list or len(data) != 2:
        raise ValueError("expected two formats")
    for x in data:
        if type(x) is not dict or set(x) != {"habit", "format"}:
            raise ValueError("missing fields")
        for k, low, high in (("habit", 6, 40), ("format", 2, 19)):
            v = x[k]
            if (type(v) is not str or not low <= len(v.split()) <= high or v.strip()!=v or
                    re.search(r"[\d\r\n{}]|https?://", v) or k == "habit" and not re.search(r"\bI\b", v)):
                raise ValueError("ineligible text")
    if any(data[0][k].casefold() == data[1][k].casefold() for k in data[0]):
        raise ValueError("repeated")
    return data


def main(args):
    jobs = {f"{i:02d}": b.fill.sha([LOCK, t]) for i, t in enumerate(TOPICS)}

    def make(client, key):
        request = wire(ASK, dict(activity=TOPICS[int(key)]), 3072)
        return dict(formats=validated(client, NAME+"/"+key, "Ground", request, parse))

    with patch.object(b.fill, "ACTIVE", AUTHOR):
        run_jobs(args, NAME, jobs, make)
    if not (args.live or args.replay):
        return
    scenes = []
    for k, fingerprint in jobs.items():
        row = json.loads((args.out/NAME/(k+".json")).read_bytes())
        require(row["policy"] == FINGERPRINT and row["input"] == fingerprint, "different scene")
        scenes.append(dict(topic=TOPICS[int(k)], options=parse(json.dumps(row["formats"]))))
    result = dict(version=LOCK, author=AUTHOR, scenes=scenes)
    print(LOCK, b.fill.sha(result), flush=True)
    if args.save:
        b.fill.save(args.save, result)


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    main(p.parse_args())
