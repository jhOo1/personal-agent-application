"""Reuse exact same-service requests on named development cohorts and journal new draws."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sqlite3

from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference
from qamc.contextual_match.usage_observability import UsageObservableSampler
from proposals.qamc_protocol_alignment.sampling import RetainedSamplingAttempt, sampling_key


def read(path):
    return json.loads(path.read_bytes())


def pin(path, value):
    if path.exists():
        assert read(path) == value, path.name
    else:
        atomic_json(path, value)


class Matched:
    def __init__(self, root, name, roster, cohorts, registration):
        self.root = root
        self.private = root / name / "private"
        self.private.mkdir(exist_ok=True, parents=True, mode=0o700)
        self.service = read_reference()[1]
        self.reg = dict(service=self.service, design=registration, roster=sorted(roster))
        pin(self.private/"REGISTERED.json", self.reg)
        self.index = defaultdict(list)
        allowed = json.dumps(sorted(roster))
        for cohort in cohorts:
            assert "/" not in cohort
            for db in sorted((root/cohort).rglob("samples.sqlite")):
                with sqlite3.connect(db.resolve().as_uri()+"?mode=ro", uri=True) as con:
                    columns = {r[1] for r in con.execute("pragma table_info(samples)")}
                    if not {"unit_json","unit_key","request_sha"} <= columns:
                        continue
                    for key,digest in con.execute("select unit_key, request_sha from samples where json_extract(unit_json,'$.root_id') in (select value from json_each(?))", (allowed,)):
                        file = db.parent/"visible"/key/"record.json"
                        if file.is_file():
                            self.index[digest].append(file)
        self.stats = {}

    def stage(self, tag, jobs, *, fresh=False, model="qwen3.8-flash"):
        logical = {}
        for (uid,arm), wire in sorted(jobs.items()):
            assert uid in self.reg["roster"] and wire["model"] == model
            key = (uid,sha(wire)) if fresh else ("",sha(wire))
            logical.setdefault(key, (uid,arm,wire))
        binding = self.private/(tag+"_bindings.json")
        matches = {}
        if binding.exists():
            matches = read(binding)
        else:
            for key, (uid,_,wire) in logical.items():
                files = [] if fresh else self.index.get(key[1], [])
                valid = []
                for file in files:
                    rec = read(file)
                    if rec["reference_config_sha256"] == self.service and rec["status"] == "OK":
                        assert read(file.with_name("request.json")) == wire
                        valid.append((rec["started_unix"], str(file.relative_to(self.root))))
                if valid:
                    matches[sha(key)] = min(valid)[1]
            pin(binding,matches)
        protocol = dict(study=self.private.parent.name, registration=sha(self.reg),stage=tag,automatic_retries=0,model=model,concurrency=8,spacing_seconds=3.1,
                        stages={f"{tag}_{w['temperature']}_{w['max_tokens']}": {field:w[field] for field in ("temperature","max_tokens")} for w in jobs.values()})
        rows, paths = [], {}
        for key,(uid,arm,wire) in logical.items():
            if sha(key) in matches:
                paths[key] = self.root / matches[sha(key)]
            else:
                unit = dict(protocol_sha256=sha(protocol), method=arm, stage=f"{tag}_{wire['temperature']}_{wire['max_tokens']}", root_id=uid,replicate=0)
                rows.append(dict(unit=unit,request=wire))
                paths[key] = self.private/tag/"visible"/sampling_key(unit)/"record.json"
        manifest = dict(protocol=protocol,units=rows)
        pin(self.private/(tag+"_service_manifest_v2.json"),manifest)
        print(f"{tag}: {len(jobs)} logical, {len(matches)} reused, {len(rows)} new slots",flush=True)
        if rows:
            sampler = UsageObservableSampler(self.private/tag, manifest)
            try:
                assert sampler.reference_sha == self.service
                pacing = self.root/"b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite"
                assert pacing.exists()
                new_control = type(sampler.control)(pacing, 3.1)
                sampler.control.close()
                sampler.control = new_control
                def send(row):
                    existing = sampler.root/"visible"/sampling_key(row["unit"])/"record.json"
                    if existing.is_file():
                        return
                    try:
                        sampler.perform(row["unit"],row["request"])
                    except (RetainedSamplingAttempt, RuntimeError):
                        pass
                with ThreadPoolExecutor(max_workers=8) as pool:
                    list(pool.map(send, rows))
            finally:
                sampler.close()
        receipts = {}
        stats = Counter(logical=len(jobs),reused=len(matches),registered=len(rows))
        for key,path in paths.items():
            rec = read(path) if path.exists() else {}
            status = rec.get("status","UNKNOWN")
            if rec:
                assert rec["reference_config_sha256"] == self.service and read(path.with_name("request.json")) == logical[key][2]
            answer = None
            if status == "OK":
                response = read(path.with_name("response.json"))
                assert response["model"] == model and rec["returned_models"] == [model]
                answer = response["answer"]
            receipts[key] = dict(status=status,answer=answer,request_sha256=key[1])
            if sha(key) not in matches:
                stats[status] += 1
                stats["tokens"] += (rec.get("usage") or {}).get("total_tokens") or 0
        self.stats[tag]=stats
        return {k:receipts[(k[0] if fresh else "",sha(w))] for k,w in jobs.items()}
