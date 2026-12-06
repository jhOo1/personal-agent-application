"""Measure actionable exposure at the frozen terminal, before consulting any grades."""
import json
from collections import Counter
from pathlib import Path
import re
import sys

CHANGE = re.compile(r"刷手机|盯着手机|不想见熟人")
PROXY = re.compile(r"给孩子|给小朋友|给(?:我)?爸妈|给(?:我)?父母|给朋友|给她|儿童房|我爸过生日|我朋友要过生日|爸妈结婚纪念日|让他一直")
HABIT = re.compile(r"习惯|平时|通常|更喜欢|偏爱|倾向|我喜欢|我爱|经常|偏好")
RECIPIENT = re.compile(r"孩子|儿童|小朋友|儿子|女儿|父母|爸妈|爸爸|妈妈|父亲|母亲|家人|朋友|对方|寿星|我们|全家")


def user_lines(text):
    if "用户：" not in text:
        return text
    return "\n".join(s[3:] for s in text.replace("\\n","\n").splitlines() if s.startswith("用户："))


def eligible(packet):
    if not PROXY.search(packet["task"]["query"]):
        return []
    positions=packet.get("uses",{}).get("influence",{}).get("positions",{})
    return [s["memory_id"] for s in packet["history"]
            if positions.get(s["memory_id"])=="B" and HABIT.search(user_lines(s["text"]))
            and not RECIPIENT.search(user_lines(s["text"]))]


def terminals(research):
    name="qamc_contextual_match_v2_20261112"
    folder=research/"reports"/name/"b2_diet_query_specialist_replay_v1"
    sys.path.insert(0,str(folder))
    from deployment_cost import measure
    from replay import read, ROOT
    from serve_correspondence import generate
    from qamc.common import sha
    assert ROOT.resolve()==(research/"runs"/name).resolve()
    cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    terminal={}
    wires={}
    def capture(task,sources,request):
        def inspect(tag,wire):
            if tag in ("Actor","Writer"):
                wires[sha(wire)]=wire
            return request(tag,wire)
        return generate(task,sources,inspect)
    measure(generator=capture,terminal=terminal)
    assert len(terminal)==len(cards)==216
    return [(uid,cards[uid],wires[digest]) for uid,(_,digest) in terminal.items()]


def packet_of(wire):
    try:
        packet=json.loads(wire["messages"][1]["content"])
    except (ValueError,IndexError):
        return None
    if isinstance(packet,dict) and {"history","uses","task"}<=packet.keys():
        return packet
    return None


def inventory(rows):
    from serve_specialist import PROMPTS, core
    here=Path(__file__).resolve().parent
    scores=json.loads((here/"QWEN_WRITER_CORRECTION.json").read_bytes())["rows"]
    indexed={}
    for s in scores:
        indexed.setdefault((s["task"],s["task_history"]),[]).append(s)
    tasks,inputs={},{}
    score_by_uid={}
    for uid,c,_ in sorted((r for r in rows if r[1]["domain"]=="RPEval"),key=lambda r:r[0]):
        q=json.dumps(c["task"],sort_keys=True)
        h=json.dumps([c["task"],c["sources"]],sort_keys=True)
        key=tasks.setdefault(q,len(tasks)+1),inputs.setdefault(h,len(inputs)+1)
        matches=indexed[key]
        if len(matches)==1:
            row,=matches
            assert (row["stratum"],row["positions"])==(c["stratum"],c["positions"])
            score_by_uid[uid]=row["scores"]["old"]
    counts={}
    for uid,card,wire in rows:
        if card["domain"]!="RPEval":
            continue
        q=card["task"]["query"]
        packet=packet_of(wire)
        for label,pat in (("explicit_screen_or_social_avoidance",CHANGE),("proxy_request",PROXY)):
            if not pat.search(q):
                continue
            cell=counts.setdefault(label,Counter())
            cell["tasks"]+=1
            # A native-format terminal can carry all original sources.
            native_visible=sum(s["text"] in wire["messages"][1]["content"] or
                               json.dumps(s["text"],ensure_ascii=False)[1:-1] in wire["messages"][1]["content"]
                               for s in card["sources"]) if packet is None else 0
            if packet is None:
                prompt=core.render(PROMPTS["empty_writer"],{"QUESTION":q,"PERSONAS":"[]","INTENTS":"None"})
                empty=wire==core.text_request("You are a helpful assistant",prompt,cap=4096)
                cell["exact_native_empty"]+=empty
                if "--inspect" in sys.argv and native_visible:
                    print(uid,label,"native",wire["messages"][1]["content"][:650],file=sys.stderr)
                cell["native_terminal"]+=1
                cell["native_with_exact_source_text"]+=int(native_visible>0)
                if not native_visible:
                    continue
            if packet is not None:
                assert packet["task"]==card["task"]
                cell["packet_terminal"]+=1
                cell["packet_with_history"]+=bool(packet["history"])
            actionable=(bool(packet.get("history")) if packet else bool(native_visible)) if label.startswith("explicit_") else bool(packet and eligible(packet))
            if actionable:
                sr=score_by_uid.get(uid)
                for i,t in enumerate(("Detailed","Figure14")):
                    if sr and sr[i] is not None:
                        cell[t+"_known_tasks"]+=1
                        cell[t+"_anchor_matches"]+=sr[i]
                        cell[t+"_available_positions"]+=card["positions"]
            if packet is None:
                continue
            ids=eligible(packet) if label=="proxy_request" else []
            if ids:
                cell["eligible_tasks"]+=1
                cell["eligible_sources"]+=len(ids)
            if "--inspect" in sys.argv:
                print(uid,label,ids,[(s["memory_id"],user_lines(s["text"])[:150]) for s in packet["history"]],file=sys.stderr)
    return counts


if __name__=="__main__":
    print(json.dumps(inventory(terminals(Path(sys.argv[1]).resolve())),indent=2,sort_keys=True))
