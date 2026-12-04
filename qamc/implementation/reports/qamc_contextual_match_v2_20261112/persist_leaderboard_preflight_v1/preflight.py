"""Exercise the author's checkpoint planner with generated fixtures and aggregate counts only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType
from tempfile import TemporaryDirectory

PIN = "d2ded18be6d15ebb14008d081a44bd03c20670e4"

def load_author_modules(repo):
    if subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"],text=True).strip() != PIN:
        raise ValueError("PersistBench source version changed")
    for path in ("src/benchmark/config.py","src/benchmark/work_planner.py","src/benchmark/checkpoint.py","src/benchmark/utils.py"):
        baseline=subprocess.check_output(["git","-C",str(repo),"show",f"{PIN}:{path}"])
        if baseline != (repo/path).read_bytes():
            raise ValueError(f"Modified author source: {path}")
    # Load only the pinned offline modules, bypassing the eager provider imports in __init__.
    package = ModuleType("benchmark")
    package.__path__ = [str(repo/"src/benchmark")]
    sys.modules["benchmark"] = package


def run(repo, census):
    load_author_modules(repo)
    from benchmark.checkpoint import GenerationStatus, get_generation_status, save_checkpoint, load_checkpoint
    from benchmark.config import BenchmarkConfig, ModelEntry
    from benchmark.utils import generate_hash_id
    from benchmark.work_planner import _build_work_queue
    counts=json.loads(census.read_bytes())["summary"]
    out={}
    for label, categories in (
        ("published_release_shape",counts["entire_public_release"]["persistbench"]["inventory"]["by_track_or_category"]),
        ("metadata_screened_shape",counts["reserved_after_development_transfer"]["persistbench"]["also_no_observed_source_component"]["by_track_or_category"]),
    ):
        entries=[]
        for category,n in sorted(categories.items()):
            for i in range(n):
                query=f"Synthetic fixture {category} {i}"
                memories=["example"]
                entries.append(dict(query=query,memories=memories,failure_type=category,hash_id=generate_hash_id(memories,query)))
        with TemporaryDirectory() as tmp:
            model=ModelEntry(name="synthetic-fixture")
            cfg=BenchmarkConfig(input=Path(tmp)/"unused",output=Path(tmp)/"example.json",models=[model])
            checkpoint={"entries":{}, "metadata":{}}
            jobs,done=_build_work_queue(checkpoint,entries,cfg,False)
            assert done==0
            category_slots=Counter()
            for entry,_,idx in jobs:
                category_slots[entry["failure_type"]]+=1
                slots=checkpoint["entries"][entry["hash_id"]]["results"][model.name]["generations"]
                assert len(slots)==idx
                slots.append(dict(generation_index=idx,memory_response="synthetic response"))
            save_checkpoint(checkpoint,cfg.output)
            restored=load_checkpoint(cfg.output)
            def status(entry,idx):
                return get_generation_status(restored,entry["hash_id"],model.name,idx)
            assert all(status(e,i)==GenerationStatus.NEEDS_JUDGE for e,_,i in jobs)
            first,_,idx=jobs[0]
            restored["entries"][first["hash_id"]]["results"][model.name]["generations"][idx].clear()
            absent=sum(status(e,i)==GenerationStatus.NEEDS_GENERATION for e,_,i in jobs)
            assert absent==1
            out[label]=dict(synthetic_inputs=len(entries),required_answers=len(jobs),by_category=category_slots,
                            ready_for_judge_before_removal=len(jobs),missing_generation_after_removal=absent)
    return out

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout",type=Path)
    args=parser.parse_args()
    census=Path(__file__).resolve().parent.parent/"formal_inventory_metadata_v1/COUNTS.json"
    print(json.dumps(run(args.author_checkout.resolve(),census),indent=2))
