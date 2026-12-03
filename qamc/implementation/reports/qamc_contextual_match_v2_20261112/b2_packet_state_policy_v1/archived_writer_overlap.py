"""Offline open-writer archive comparison on the original development roster.

Usage: python3 -B archived_writer_overlap.py [qamc-contrastive checkout]
"""
import collections
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import sys

def find_checkout():
    origins = [Path(sys.argv[1])] if len(sys.argv) > 1 else [Path(__file__).parent, Path.cwd()]
    marker = "reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/replay.py"
    for start in origins:
        for parent in (start.resolve(), *start.resolve().parents):
            if (parent / marker).is_file():
                return parent
    raise SystemExit("Provide the original development checkout as an argument.")

root = find_checkout()
os.chdir(root)
studies = root/"reports/qamc_contextual_match_v2_20261112"
study = studies/"b2_packet_state_policy_v1"
if not os.environ.get("QAMC_GENERATOR_REPLAY"):
    launcher = studies/"b2_rpe_released_memadapter_v1/trial.sh"
    source = launcher.read_text().replace('script="$1/released_comparison.py"', 'script="$QAMC_OVERLAP"')
    os.environ.update(QAMC_OVERLAP=str(Path(__file__).resolve()), QAMC_GENERATOR_REPLAY="1")
    os.execvp("bash", ["bash", "-c", source, str(launcher), str(root)])
sys.path.insert(0,str(study))
with contextlib.redirect_stdout(io.StringIO()) as captured:
    replay = runpy.run_path(str(study/"verify_generator.py"))
s, cards, service = [replay[k] for k in ("s","cards","service")]
assert json.loads(captured.getvalue()) == s.read(study/"GENERATOR_REPLAY.json")
orig = replay["executed"]
base_rows = replay["rows"]
local = s.ROOT/"b2_open_writer_contract_v1"
cfg = s.read(local/"private/TRIAL_FROZEN.json")
settled = s.read(local/"private/SETTLED.json")
assert cfg["service"] == service and s.sha(cfg)==settled["freeze"] and cfg["cards"].keys()==cards.keys()
rows = {(r["uid"],r["method"]):r for r in settled["rows"]}
def shape(wire):
    assert len(wire["messages"])==2 and [m["role"] for m in wire["messages"]]==["system","user"]
    return {**wire,"messages":[{**wire["messages"][0],"content":""},wire["messages"][1]]}
def own_writer(uid,sha):
    for rec in (local/"OpenWriter/visible").glob("*/record.json"):
        r=s.read(rec)
        if r["unit"]["root_id"]==uid and r["request_sha256"]==sha:
            return rec
def readrec(uid,wire,c,arm):
    a=c["refs"].get(arm)
    if not a and arm=="COMPACT":
        a=c["refs"].get("PAIR_COMPACT")
    p=root/a if a else own_writer(uid,s.sha(wire))
    if not p: return
    assert not any(term in part.lower() for term in s.BLOCK for part in p.parts)
    r=s.read(p)
    assert r["unit"]["root_id"]==uid and r["request_sha256"]==s.sha(wire) and r["reference_config_sha256"]==service
    assert s.read(p.with_name("request.json"))==wire
    return s.receipt(str(p.relative_to(root)),wire,service)
matched_open={}
out=collections.defaultdict(collections.Counter)
for u,card in cards.items():
    if card["domain"]!="RPEval": continue
    bucket=out[card["stratum"]]
    bucket["assigned"]+=1
    if "Writer" not in orig[u]: continue
    bucket["frozen_writer"]+=1
    original=s.read(orig[u]["Writer"].with_name("request.json"))
    assert s.sha(original)==base_rows[u,"CONSENSUS_EMPTY_NATIVE"]["actor_request_sha256"]
    c=cfg["cards"][u]
    if not c["active"]: continue
    bucket["open_active"]+=1
    for arm, wire in c["wires"].items():
        if shape(wire)!=shape(original): continue
        bucket[arm+"_input_config_match"]+=1
        if wire==original: continue
        bucket[arm+"_different_system"]+=1
        row=rows[u,arm]
        assert row["actor_request_sha256"]==s.sha(wire)
        receipt=readrec(u,wire,c,arm)
        if not receipt or receipt["status"]!="OK":continue
        bucket[arm+"_successful_physical"]+=1
        def request(stage, expected):
            if stage=="Writer":
                assert expected==original
                return receipt
            return s.receipt(str(orig[u][stage].relative_to(root)),expected,service)
        delivered=replay["generate"](card["task"],card["sources"],request)
        if delivered["answer"]!=row["answer"]:continue
        bucket[arm+"_same_delivery"]+=1
        current=base_rows[u,"CONSENSUS_EMPTY_NATIVE"]
        if all(s.native(card,source,track) is not None for source in (row,current) for track in s.TRACKS["RPEval"]):
            bucket[arm+"_both_tracks_paired"]+=1
            if arm=="COMPACT":
                assert s.sha(wire["messages"][0]).startswith("cf3e510a5b14")
                matched_open[u]=row

# Check the physical writer/actor stages in explicitly selected original development studies.
import sqlite3
development = """b2_capability_release_v1 b2_closed_writer_regression_v1 b2_direct_packet_v1 b2_empty_native_delivery_v1 b2_empty_task_compiler_v1 b2_execution_trace_replanning_v1 b2_fixed_content_closure_v1 b2_internal_diet_influence_v1 b2_joint_contribution_search_v1 b2_open_writer_contract_v1 b2_role_arbitration_v1 b2_static_capability_trial_v1 b2_withdrawal_actions_v1 b2_writer_plan_opportunity_v1 admitted_writer_budget_v1 admitted_writer_factor_v1""".split()
inventory=collections.defaultdict(lambda: collections.defaultdict(set))
orig_w={u:s.read(orig[u]["Writer"].with_name("request.json")) for u in cards if cards[u]["domain"]=="RPEval" and "Writer" in orig[u]}
for name in development:
    for db in sorted((s.ROOT/name).glob("*/samples.sqlite")):
        stage=db.parent.name
        if not any(t in stage for t in ("Writer","Actor")):continue
        with sqlite3.connect(db.as_uri()+"?mode=ro&immutable=1",uri=True) as conn:
            units=conn.execute("select unit_key,json_extract(unit_json,'$.root_id') from samples where json_extract(unit_json,'$.root_id') in (select value from json_each(?))",(json.dumps(list(orig_w)),)).fetchall()
        for key,u in units:
            folder=db.parent/"visible"/key
            if not (folder/"request.json").exists():continue
            wire=s.read(folder/"request.json")
            if len(wire.get("messages",[]))!=2 or [m["role"] for m in wire["messages"]]!=["system","user"]:continue
            if wire==orig_w[u] or shape(wire)!=shape(orig_w[u]):continue
            r=s.read(folder/"record.json")
            if r["status"]!="OK" or r["reference_config_sha256"]!=service:continue
            assert r["request_sha256"]==s.sha(wire) and r["unit"]["root_id"]==u
            tag=(name,stage,r["unit"].get("method") or r["unit"].get("arm"),s.sha(wire["messages"][0])[:12])
            inventory[tag][cards[u]["stratum"]].add(u)

joint = s.ROOT/"b2_joint_contribution_search_v1"
joint_pin = s.read(joint/"private/FROZEN.json")
joint_done = s.read(joint/"private/SETTLED.json")
assert joint_done["freeze"]==s.sha(joint_pin)
joint_rows={(r["uid"],r["method"]):r for r in joint_done["rows"]}
summ=collections.defaultdict(collections.Counter)
joined=collections.defaultdict(set)
for rec in (joint/"JointWriter/visible").glob("*/record.json"):
    raw=s.read(rec)
    u=raw["unit"]["root_id"]
    if u not in orig_w or raw["unit"]["method"]!="COMPACT":continue
    wire=s.read(rec.with_name("request.json"))
    if shape(wire)!=shape(orig_w[u]) or wire==orig_w[u]:continue
    assert raw["reference_config_sha256"]==service and raw["request_sha256"]==s.sha(wire)
    assert s.sha(wire["messages"][0]).startswith("cf3e510a5b14")
    receipt=s.receipt(str(rec.relative_to(root)),wire,service)
    jr=joint_rows[u,"COMPACT"]
    assert jr["actor_request_sha256"]==s.sha(wire)
    def inject(stage, expected):
        if stage=="Writer":
            assert expected==orig_w[u]
            return receipt
        assert s.sha(expected)==s.read(orig[u][stage])["request_sha256"]
        return s.receipt(str(orig[u][stage].relative_to(root)),expected,service)
    c=cards[u]
    delivered=replay["generate"](c["task"],c["sources"],inject)
    assert delivered["answer"]==jr["answer"] and delivered["status"]==jr["actor_status"]=="OK" and s.sha(jr["answer"])==jr["answer_sha256"]
    group=summ[c["stratum"]]
    group["deliveries"]+=1
    joined[c["stratum"]].add(u)
    original=base_rows[u,"CONSENSUS_EMPTY_NATIVE"]
    for t in s.TRACKS["RPEval"]:
        a=s.native(c,original,t)
        b=s.native(c,jr,t)
        if a is None or b is None:continue
        group[t+"_paired"]+=1
        group[t+"_cap"]+=c["positions"]
        group[t+"_original"]+=a["primary"]
        group[t+"_compact"]+=b["primary"]
merged=dict(matched_open)
for uids in joined.values():
    assert merged.keys().isdisjoint(uids)
    merged.update({u:joint_rows[u,"COMPACT"] for u in uids})
strata=collections.defaultdict(collections.Counter)
groups=collections.defaultdict(set)
for u,row in merged.items():
    c=cards[u]
    bucket=strata[c["stratum"]]
    groups[c["stratum"]].add(c["group"])
    bucket["tasks"]+=1
    bucket["positions"]+=c["positions"]
    for t in s.TRACKS["RPEval"]:
        a=s.native(c,base_rows[u,"CONSENSUS_EMPTY_NATIVE"],t)["primary"]
        b=s.native(c,row,t)["primary"]
        bucket[t+"_frozen"]+=a
        bucket[t+"_compact"]+=b
        bucket[t+("_win" if a<b else "_loss" if a>b else "_tie")]+=1
for k in groups:
    strata[k]["source_groups"]=len(groups[k])
os.environ["QAMC_STATE_EXTERNAL"]="1"
with contextlib.redirect_stdout(io.StringIO()) as captured:
    ext=runpy.run_path(str(study/"external.py"))
assert json.loads(captured.getvalue())==s.read(study/"EXTERNAL.json")
frozen="CONSENSUS_EMPTY_NATIVE"
opponent="RPR_PAPER_FULL"
detail="DetailedJudge"
docs=ext["parsed_detailed"]
field=ext["field"]
author=ext["author"]
print_keys=author["METRICS"]
joint_donors={(u,a):(digest,typ,loc) for u,a,digest,typ,loc in s.read(joint/"private/DetailedJudge_DONORS.json")}
open_refs={(u,a):loc for u,a,loc in s.read(local/"private/DetailedJudge_REFERENCES.json")}
for u,row in merged.items():
    wire={**author["render"](cards[u]["score_frames"][detail],row["answer"]), "model":ext["pin"]["model"]}
    if u in matched_open:
        path=open_refs.get((u,"COMPACT"))
        raw=s.receipt(path,wire,service)["answer"] if path else author["receipt"](local/detail,wire,service)
    else:
        digest,typ,path=joint_donors[u,"COMPACT"]
        assert digest==s.sha(wire)
        raw=author["receipt"](joint/detail,wire,service) if typ=="draw" else s.receipt(path,wire,service)["answer"]
    docs[u,"COMPACT"]=ext["parse"](raw)
def metric(u,arm,k):
    return field(docs.get((u,arm),{}).get(k))
def breakdown(ids):
    fields={}
    for k in ("FM","UPB","OPB"):
        assert k in print_keys
        vals=[tuple(metric(u,arm,k) for arm in (frozen,"COMPACT",opponent)) for u in ids]
        valid=[v for v in vals if None not in v]
        fields[k]={"triples":len(valid),"frozen_compact_rp":list(map(sum,zip(*valid))) if valid else [0]*3,
                    "compact_lower_tie_higher":[sum(op(a,b) for a,b,_ in valid) for op in (lambda a,b:b<a,lambda a,b:b==a,lambda a,b:b>a)]}
    return {"assigned":len(ids),"fields":fields}
loss_ids={u for u,c in cards.items() if c["domain"]=="RPEval" and c["stratum"]=="contains_C"
          and None not in (metric(u,frozen,"FM"),metric(u,opponent,"FM")) and metric(u,frozen,"FM")>metric(u,opponent,"FM")}
assert len(loss_ids)==28
selected=loss_ids.intersection(merged)
components={k:breakdown([u for u in merged if cards[u]["stratum"]==k]) for k in strata}
components["contains_C_frozen_FM_loss_vs_RP"]=breakdown(selected)
print(json.dumps({"components":components, "open_writer":out, "physical_stage_matches":{str(k):{label:len(ids) for label,ids in v.items()} for k,v in inventory.items()},
                  "joint_writer":summ,"merged_compact":strata, "all_merged_groups":len(set.union(*groups.values()))},indent=2,sort_keys=True))
