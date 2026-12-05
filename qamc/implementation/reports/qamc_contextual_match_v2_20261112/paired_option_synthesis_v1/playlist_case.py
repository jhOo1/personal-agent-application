"""Replay the previously inspected playlist conflict; offline diagnostic only."""
from pathlib import Path
import json
import sys


def read(path):
    return json.loads(path.read_bytes())


def replay(root):
    earlier = read(root / "support_action_review_v1/0/request.json")
    pair = json.loads(earlier["messages"][1]["content"])
    study = root / "paired_option_synthesis_v1"
    grades = read(study / "private/SETTLED.json")["grades"]
    rows = {}
    for path in (study / "Writer/visible").glob("*/record.json"):
        packet = json.loads(read(path.with_name("request.json"))["messages"][1]["content"])
        if packet["task"] != pair["task"] or set(packet["draft_answers"]) != {pair["X"], pair["Y"]}:
            continue
        uid = read(path)["unit"]["root_id"]
        arm = read(path)["unit"]["method"]
        answer = read(path.with_name("response.json"))["answer"]
        if arm == "OPTION":
            assert "10分钟雨声+壁炉 → 15分钟慢钢琴 → 5分钟温柔故事" in answer
            assert "30或45分钟定时关闭" in answer
            segments, timer = [10, 15, 5], 30
        else:
            assert arm == "FREE" and "10分钟雨声/壁炉 → 15分钟慢钢琴或身体扫描 → 15分钟温柔故事" in answer
            assert "30–60分钟定时关闭" in answer
            segments, timer = [10, 15, 15], 30
        row = dict(segment_minutes=segments, minimum_timer_minutes=timer,
                   final_segment_minutes_lost_at_minimum=max(0, sum(segments) - timer))
        for track, table in grades.items():
            cell = table.get(uid, {}).get(arm, {})
            row[track] = cell.get("match", cell).get("matched")
        assert arm not in rows
        rows[arm] = row
    assert set(rows) == {"FREE", "OPTION"}
    return rows


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
