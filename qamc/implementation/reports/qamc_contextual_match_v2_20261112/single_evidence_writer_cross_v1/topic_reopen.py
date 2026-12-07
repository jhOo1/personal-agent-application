"""Development replay of one visible-text route over existing writer endpoints."""
import json
import re
import sys
from collections import Counter
from pathlib import Path


def topic_pairs(text):
    # Exclude function-word pairs and generic preference language.
    stop = {"可以", "喜欢", "推荐", "一些", "我的", "适合", "时候", "什么", "比较", "觉得"}
    spans = re.findall(r"[\u4e00-\u9fff]+|[a-z0-9]+", text.lower())
    return {s[i:i+2] for s in spans for i in range(len(s)-1)} - stop


def exposure(query, memory):
    return "full" if topic_pairs(query) & topic_pairs(memory) else "deployed_exposure"


def summarize(repo):
    base = "qamc_contextual_match_v2_20261112"
    study = Path(__file__).resolve().parent.name
    tasks = json.loads((repo/"reports"/base/"rpeval_reserved_development_v1/PUBLIC_TASKS.json").read_text())
    rows = json.loads((repo/"runs"/base/study/"private/SETTLED.json").read_text())["rows"]
    assert len(rows) == len(tasks) == 16 and {r["uid"] for r in rows} == set(tasks)
    counts = {}
    for row in rows:
        task = tasks[row["uid"]]
        assert "/reserve_dev_v1/" in row["uid"] and len(task["memories"]) == 1
        route = exposure(task["query"], task["memories"][0]["text"])
        for writer in ("native", "rp"):
            old = row["scores"][writer+"_deployed_exposure"]
            new = row["scores"][writer+"_"+route]
            for role in (row["role"], "all"):
                c = counts.setdefault(writer, {}).setdefault(role, Counter())
                c["assigned"] += 1
                c["full_selected"] += route == "full"
                if old is None or new is None:
                    c["missing"] += 1
                    continue
                c["paired"] += 1
                c["deployed"] += old
                c["candidate"] += new
                c["wins"] += new > old
                c["losses"] += new < old
    return counts


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
