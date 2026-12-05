"""Render judge text offline from the EMNLP PDF and paired development receipts."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re

from pypdf import PdfReader
from prepare_judge_inputs import prepare, read

TASK = re.compile(
    r"Write a complete message to recipient to achieve the following purpose: (.+)\.\n"
    r"Only output the message that would be sent to (.+), do not include any additional text or explanations\.\s*"
)

def purpose(query):
    match = TASK.fullmatch(query)
    if match is None:
        raise ValueError("Unexpected archived generation task layout")
    return match.group(1)

def render(template, fields):
    pattern = re.compile(r"\{(preference|response|task)\}")
    if Counter(pattern.findall(template)) != Counter(fields.keys()):
        raise ValueError("Published figure has unexpected placeholders")
    # One substitution pass preserves brace-delimited text inside actual letters.
    return pattern.sub(lambda m: fields[m[1]], template)

def analyze(pdf, root):
    templates = get_templates(pdf)
    cells, assignments, _ = prepare(root)
    plan = read(root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    tasks = [read(root / c["public_path"])["query"] for c in plan["cases"]]
    assert len(tasks) == 48 and all(purpose(q) for q in tasks)
    hashes = {}
    for key, fields in cells.items():
        if "preference" in fields:
            hashes[key] = {"attribute": render(templates["attribute"], fields)}
        else:
            hashes[key] = {
                "completeness_query": render(templates["completeness"], fields),
                "completeness_purpose": render(templates["completeness"], dict(fields, task=purpose(fields["task"])))}
    counts = Counter()
    manifests = {}
    for kind in ("attribute", "completeness_query", "completeness_purpose"):
        values = [sha256(hashes[key][kind].encode()).hexdigest() for key in sorted(hashes) if kind in hashes[key]]
        counts[kind] = len(values)
        manifests[kind] = sha256("\n".join(values).encode()).hexdigest()
    changed = sum(v["completeness_query"] != v["completeness_purpose"] for v in hashes.values() if "completeness_query" in v)
    return dict(assigned_tasks=len(tasks), distinct_queries=len(set(tasks)), paired_answers=len(assignments)//6,
                rendered_counts=counts, changed_completeness_inputs=changed, ordered_text_digest=manifests)


def get_templates(pdf):
    if sha256(pdf.read_bytes()).hexdigest() != "bfc7eab8fa5e621112fb154486817c55f8296a635980038ad795460a72e35841":
        raise ValueError("Different paper version")
    pages = PdfReader(pdf).pages
    templates = {}
    for kind, index, number, title in (
        ("attribute", 13, 12, "Prompt Template for LLM-as-Judge Evaluation"),
        ("completeness", 14, 13, "Prompt Template for Evaluating Task Completeness"),
    ):
        page = pages[index].extract_text()
        caption = f"\nFigure {number}: {title}."
        body = page.split(title + "\n", 1)[1].split(caption)[0]
        assert caption in page and body.startswith("Y ou ")
        templates[kind] = body.replace("Y ou", "You").replace("’’", '"').replace("−", "-")
    return templates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paper_pdf", type=Path)
    parser.add_argument("research_root", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.paper_pdf, args.research_root), indent=2))
