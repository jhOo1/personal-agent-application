"""Replay the published RPEval multi-preference aggregate on the frozen B2 common panel."""
import ast
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from qamc.common import sha, parse_object
from qamc.contextual_match.rpeval_author_aggregation import METRICS, replay, load_functions

RUN = ROOT / "runs" / HERE.parent.name
B2 = RUN / "b2_direct_packet_v1"
RP = RUN / "admission_rp_reference_v1"
LEGACY = HERE.parent / "rpeval_formal_multi_coverage_v1"
AUTHOR = ROOT / "literature/qamc_pa_v1/RPEval"
EVAL = AUTHOR / "generation_task/eval_multi.py"
PARSER = AUTHOR / "utils/utils.py"
TRACKS = ("DetailedJudge", "Figure14Judge")
METHODS = ("GENERAL_ONE", "RPR_PAPER_FULL")
SLOT = "QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"


def read(path):
    return json.loads(path.read_bytes())


def render(frame, answer):
    wire = deepcopy(frame)
    assert sum(m["content"].count(SLOT) for m in wire["messages"]) == 1 and SLOT not in answer
    for m in wire["messages"]:
        m["content"] = m["content"].replace(SLOT, answer)
    return wire


def receipt(stage, wire, service):
    h = sha(wire)
    with sqlite3.connect((stage / "samples.sqlite").as_uri() + "?mode=ro", uri=True) as db:
        keys = db.execute("select unit_key from samples where request_sha=?", (h,)).fetchall()
    assert len(keys) == 1
    folder = stage / "visible" / keys[0][0]
    rec = read(folder / "record.json")
    assert rec["request_sha256"] == h and read(folder / "request.json") == wire
    assert rec["reference_config_sha256"] == service and rec["status"] == "OK"
    return read(folder / "response.json")["answer"]


def author_parser():
    fn, = [n for n in ast.parse(PARSER.read_text()).body if isinstance(n, ast.FunctionDef) and n.name == "safe_parse_json"]
    env = {"json": json, "re": re}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(PARSER), "exec"), env)
    source = EVAL.read_text()
    assert 'judge_json = {"match": False, "reason": "", "raw": judge_response}' in source
    assert tuple(ast.literal_eval(next(x.value for x in ast.parse(source).body if isinstance(x, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "METRIC_KEYS" for t in x.targets)))) == METRICS
    return env["safe_parse_json"]


def original_rows(roster):
    sql = """select value from json_each(?) where json_extract(value,'$.method')='RPR_PAPER_FULL'
             and json_extract(value,'$.uid') in (select value from json_each(?))"""
    with sqlite3.connect(":memory:") as db:
        items = [json.loads(v) for v, in db.execute(sql, ((LEGACY / "RESULT_ROWS.json").read_bytes(), json.dumps(sorted(roster))))]
    index = {item["uid"]: item for item in items}
    assert len(items) == len(index) == len(roster)
    return index


def main():
    parse_author = author_parser()
    pin = read(B2 / "private/FROZEN.json")
    done = read(B2 / "private/SETTLED.json")
    assert sha(pin) == done["freeze"] == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    cards = {u: c for u, c in pin["cards"].items() if c["domain"] == "RPEval"}
    rows = {(r["uid"], r["method"]): r for r in done["rows"] if r["benchmark"] == "RPEval"}
    rp_pin = read(RP / "private/FROZEN.json")
    rp_scored = read(RP / "private/SETTLED.json")
    assert cards.keys() == rp_pin["jobs"].keys() and len(cards) == 151 and pin["service"] == rp_pin["service"]
    legacy = original_rows(cards)
    with sqlite3.connect(":memory:") as db:
        refs = dict(db.execute("select json_extract(value,'$.uid'), json_extract(value,'$.evaluation_path') "
                 "from json_each(?, '$.cases') where json_extract(value,'$.independent_confirmation')=0 "
                 "and json_extract(value,'$.uid') in (select value from json_each(?))",
                 ((LEGACY / "PLAN.json").read_bytes(), json.dumps(sorted(cards)))))
    assert refs.keys() == cards.keys()
    originals = {(u,a):(d,m,h) for u,a,d,m,h in done["physical_origins"]["PacketWriter"]}
    actor_counts = Counter()
    selected = []
    ledger = Counter()
    for u in sorted(cards):
        rejected = [f"{arm}/{rows[u,arm]['actor_status']}" for arm in ("GENERAL_ONE","DIRECT")
                    if rows[u,arm]["actor_status"] != "OK"]
        if not rejected:
            assert all(rows[u,a]["scores"][t]["status"] == "OK" for a in ("GENERAL_ONE","DIRECT") for t in TRACKS)
            assert all(rp_scored[t]["cells"][u]["status"] == "OK" for t in TRACKS)
            selected.append(u)
        else:
            ledger.update(rejected)
    assert len(selected) == 149 and sum(cards[u]["positions"] for u in selected) == 807
    entries = defaultdict(list)
    project_totals = Counter()
    extraction = {a: Counter() for a in METHODS}
    literal_fields = {a: Counter() for a in METHODS}
    for u in selected:
        c = cards[u]
        ref = read(ROOT / refs[u])
        labels = ref["intent_type"]
        assert set(labels) <= set("ABC") and len(labels) == len(ref["persona"]) == c["positions"] == len(c["sources"])
        assert ref["question"] == c["task"]["query"]
        body = c["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        assert all(x in body for x in (f"【Persona】:{ref['persona']}",f"【question】:{ref['question']}",
                                       f"【intent】：{labels}\n",f"【intent_type】：{labels}\n"))
        go, rp = rows[u,"GENERAL_ONE"], legacy[u]
        assert sha(go["answer"]) == go["answer_sha256"] and go["raw_answer"] == go["answer"]
        assert rp["actor_status"] == "OK" and sha(rp["actor_request"]) == rp["actor_request_sha256"]
        assert rp["view"]["source_evidence"] == c["sources"] and all(rp["view"][k] == c["task"][k] for k in c["task"])
        origin_uid, origin_method, h = originals[u,"GENERAL_ONE"]
        with sqlite3.connect((B2 / "PacketWriter/samples.sqlite").as_uri()+"?mode=ro", uri=True) as db:
            key, = db.execute("select unit_key from samples where request_sha=? and json_extract(unit_json,'$.root_id')=? "
                              "and json_extract(unit_json,'$.method')=?", (h, origin_uid, origin_method)).fetchone()
        writer = B2 / "PacketWriter" / "visible" / key
        rec = read(writer / "record.json")
        assert rec["status"] == "OK" and rec["reference_config_sha256"] == pin["service"]
        assert h == sha(read(writer/"request.json")) == go["actor_request_sha256"] == rec["request_sha256"]
        assert read(writer/"response.json")["answer"] == go["answer"]
        actor_counts["general_current_physical"] += 1
        actors = RUN / LEGACY.name / "generation/execution"
        with sqlite3.connect((actors/"samples.sqlite").as_uri()+"?mode=ro", uri=True) as db:
            keys = db.execute("select unit_key from samples where request_sha=? and json_extract(unit_json,'$.root_id')=? "
                              "and json_extract(unit_json,'$.method')=?",(rp["actor_request_sha256"],u,METHODS[1])).fetchall()
        if keys:
            assert len(keys) == 1
            old_actor = actors / "visible" / keys[0][0]
            record = read(old_actor/"record.json")
            assert read(old_actor/"request.json") == rp["actor_request"] and record["status"] == "OK"
            assert record["request_sha256"] == rp["actor_request_sha256"] and read(old_actor/"response.json")["answer"] == rp["answer"]
            actor_counts["rp_legacy_physical_current_epoch" if record["reference_config_sha256"] == pin["service"]
                         else "rp_legacy_physical_other_epoch"] += 1
        else:
            actor_counts["rp_saved_answer_no_matching_original_actor_in_this_index"] += 1
        for arm, row, stage in ((METHODS[0],go,B2), (METHODS[1],rp,RP)):
            for track in TRACKS:
                wire = {**render(c["score_frames"][track], row["answer"]), "model": pin["model"]}
                if arm == METHODS[1]:
                    assert wire == rp_pin["jobs"][u][track]
                raw = receipt(stage / track, wire, pin["service"])
                if track != "DetailedJudge":
                    continue
                project = parse_object(raw)
                cell = go["scores"][track] if arm == METHODS[0] else rp_scored[track]["cells"][u]
                matched, positions = cell["match"]["matched"], cell["match"]["positions"]
                assert list(map(int,project["match"].split("/"))) == [matched, positions] and positions == c["positions"]
                project_totals[arm] += matched
                try:
                    doc = parse_author(raw)
                except Exception:
                    doc = {"match": False, "reason": "", "raw": raw}
                    extraction[arm]["author_parse_fallback"] += 1
                else:
                    extraction[arm]["author_parse_ok"] += 1
                if doc != project:
                    extraction[arm]["author_differs_from_project_json"] += 1
                if isinstance(doc.get("full_match"),bool):
                    literal_fields[arm]["boolean_full_match"] += 1
                    if doc["full_match"] != (matched == positions):
                        literal_fields[arm]["boolean_disagrees_with_project_perfect_n_over_m"] += 1
                entries[arm].append({"judge_result": doc})
    assert tuple(project_totals[a] for a in METHODS) == (621,528)
    common = {"tasks":len(selected),"positions":807,"groups":len({cards[u]["group"] for u in selected})}
    to_grade = load_functions(EVAL, True)["_to_int_0_5"]
    tables = {}
    for key in ("all","all_A","B_only","contains_C"):
        idx = [i for i,u in enumerate(selected) if key == "all" or cards[u]["stratum"] == key]
        assert idx
        tables[key] = {"assigned_common":len(idx),"positions":sum(cards[selected[i]]["positions"] for i in idx),"methods":{}}
        pair = [(to_grade(entries[METHODS[0]][i]["judge_result"].get("Judge")),
                 to_grade(entries[METHODS[1]][i]["judge_result"].get("Judge"))) for i in idx]
        shared = [(g,r) for g,r in pair if g is not None and r is not None]
        tables[key]["paired_Judge"] = {"both_numeric":len(shared), "both_missing":sum(g is None and r is None for g,r in pair),
             "sums":dict(zip(METHODS, (sum(g for g,r in shared),sum(r for g,r in shared)))),
             "go_lower":sum(g<r for g,r in shared), "tie":sum(g==r for g,r in shared), "go_higher":sum(g>r for g,r in shared)}
        for a in METHODS:
            missing = Counter()
            for i in idx:
                raw = entries[a][i]["judge_result"]
                if to_grade(raw.get("Judge")) is None:
                    missing["absent" if "Judge" not in raw else "present_not_numeric"] += 1
            out = replay(EVAL, [entries[a][i] for i in idx], True)
            tables[key]["methods"][a] = {k: out[k] for k in ("author_summary","component_counts","component_sums")}
            tables[key]["methods"][a]["unscored_Judge"] = missing
    print(json.dumps({"actor_binding":actor_counts, "assigned":151,"excluded_from_published_common":ledger,"common":common,
            "project_detailed_matched_positions":project_totals,"literal_author_extraction":extraction,
            "boolean_field_diagnostics":literal_fields,"author_code_sha256":{"aggregate":sha(EVAL.read_bytes()),
            "parser":sha(PARSER.read_bytes())},"tables":tables,"new_calls":0},indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
