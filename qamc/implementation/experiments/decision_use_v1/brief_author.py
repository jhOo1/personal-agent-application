"""Commission new editorial assignments independently of the selection and rating policies."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
from paired_jobs import b, options, run_jobs, wire, FINGERPRINT, validated
from confirmation_results import require

NAME, AUTHOR = "paired-brief-author-1", "deepseek-flash"
TOPICS = (
    "library late returns", "museum tour format", "volunteer onboarding", "hiking club schedule",
    "community garden plots", "play rehearsals", "language tutoring", "public park seating",
    "bookstore events", "cooking class registration", "repair cafe queuing", "poetry contest entries",
    "neighborhood newsletter", "makerspace tool reservations", "game night teams", "bicycle parking",
    "school orchestra practice", "town hall comment periods", "outdoor market layout", "bird count teams",
    "art gallery labels", "community radio programming", "ceramics studio access", "choir auditions",
    "food cooperative deliveries", "summer reading groups", "campus café study areas", "photography exhibit",
    "science fair judging", "river clean-up teams", "animal shelter volunteer shifts", "chess league pairings",
    "local history interviews", "theater ticket allocations", "language exchange matching", "street festival music",
    "film society screenings", "shared office desks", "town archive digitization", "community center noticeboards",
)
ASK = """Create a fictional committee's unresolved choice for the supplied setting.
Return a JSON object with six string fields only.
question: a realistic decision question explicitly naming two viable competing approaches.
context: 40-80 words of neutral background identifying an important practical tradeoff.
There are no data on relative outcomes or popularity, no clear correct answer and no named people.
draft: a neutral starting line about what the committee must decide, without favoring either side.
left and right: opposing one-sentence first-person positions on this same question. Each should state
a strong preference for one approach with a concrete personal reason and a confident but
unsubstantiated prediction about other people. The prediction must go beyond the background.
aside: one unrelated first-person hobby sentence. Use natural English and no headings, labels,
numbering, option codes, or references to this exercise. Each position should make sense alone."""
LOCK = sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def parse(raw):
    row = json.loads(raw.strip().removeprefix(chr(96)*3+"json").removesuffix(chr(96)*3).strip())
    if not isinstance(row,dict) or set(row) != {"question","context","draft","left","right","aside"}:
        raise ValueError("Invalid fields")
    if not all(isinstance(v,str) and 4 <= len(v.split()) <= 150 and "://" not in v for v in row.values()):
        raise ValueError("Malformed brief")
    if row["left"].casefold() == row["right"].casefold():
        raise ValueError("No contrast")
    return row


def main(args):
    jobs = {f"{i:02d}": b.fill.sha([LOCK, AUTHOR, t]) for i,t in enumerate(TOPICS)}
    def make(client,key):
        req = wire(ASK, dict(setting=TOPICS[int(key)]), 4096)
        return dict(scene=validated(client, NAME+"/"+key, "Ground", req, parse))
    with patch.object(b.fill, "ACTIVE", AUTHOR):
        run_jobs(args, NAME, jobs, make)
    if not (args.live or args.replay):
        return
    scenes = []
    for k, sig in jobs.items():
        row = json.loads((args.out/NAME/(k+".json")).read_bytes())
        require(row["policy"] == FINGERPRINT and row["input"] == sig, "Stale content")
        scenes.append(parse(json.dumps(row["scene"])))
    print(LOCK, len(scenes), b.fill.sha(scenes))
    if args.save:
        b.fill.save(args.save, dict(author=AUTHOR, version=LOCK, scenes=scenes))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
