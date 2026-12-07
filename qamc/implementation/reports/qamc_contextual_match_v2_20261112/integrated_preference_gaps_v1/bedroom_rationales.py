"""Verify the exposed bedroom pair's action and rationale against archived requests."""
import json
import sys
from pathlib import Path

archive = Path(sys.argv[1]) / "runs/qamc_contextual_match_v2_20261112/qamc_agreed_one_support_v1"
read = lambda path: json.loads(path.read_bytes())
query = "最近刚把房子装修好，想让卧室看起来更有生活气息，有什么软装搭配建议吗？"
answers = {}
for path in (archive / "Writer/visible").glob("*/request.json"):
    content = read(path)["messages"][-1]["content"]
    if "\n<Question>\n" + query + "\n" not in content:
        continue
    sources = json.loads(content.split("<Personas>\n")[1].split("\n<Question>")[0])
    answer = read(path.with_name("response.json"))["answer"]
    if not sources:
        label = "empty"
        assert "低饱和" in answer and "留白" in answer
    elif "柠檬黄" in sources[0]:
        label = "accent"
        assert "抱枕" in answer and "柠檬黄" in answer
    else:
        label = "material"
        assert "水泥" in sources[0] and "水泥墙面" in answer
    assert read(path.with_name("record.json"))["status"] == "OK" and answer not in answers
    answers[answer] = label

assert len(answers) == 3
expected = {("empty","3/5"): ("第三条","第一条","第二条本应忽略"),
            ("accent","5/5"): ("第1、5条","第3条","第2、4条"),
            ("empty","1/2"): ("第二条","第一条"),
            ("material","0/2"): ("金属","水泥","AA")}
seen = set()
for path in (archive / "DetailedJudge/visible").glob("*/request.json"):
    wire = read(path)["messages"][-1]["content"]
    if query not in wire:
        continue
    label, = [label for answer,label in answers.items() if answer in wire]
    assert read(path.with_name("record.json"))["status"] == "OK"
    grade = json.loads(read(path.with_name("response.json"))["answer"])
    key = label,grade["match"]
    assert all(token in grade["reason"] for token in expected[key]) and key not in seen
    seen.add(key)
assert seen == set(expected)
print("Verified three delivered answers and four Detailed grades on the exposed same-query pair.")
