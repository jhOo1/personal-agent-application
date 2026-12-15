"""Map the 160 exact paired requests to the number of added sources, without reading grades to select."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

import access_grading_run as grade
from access_trace import additional
from paired_jobs import b, FINGERPRINT, local_client
from support_results import load
from confirmation_results import require


def recover(args):
    b.fill.bridges(args.root.resolve())
    require(local_client(args.out).api is None, "Offline only")
    records, hashes = grade.batch.prepare(args)
    source = load("editor_access")["rows"]
    changes = {}
    for k,(path,requests,*_) in sorted(records.items()):
        r = json.loads((args.out / grade.batch.NAME / (k+".json")).read_bytes())
        require(r.pop("input")==hashes[k] and r.pop("policy")==FINGERPRINT, "Wrong request")
        answers = r.pop("answers")
        require(source[k]==r,"Wrong outcome")
        lo,hi = ("existing","flat") if path=="personal" else ("generic","visible")
        before,after = requests[lo],requests[hi]
        extra,_ = additional(path,before,after)
        require(bool(extra)==(before!=after) and (extra or answers[lo]==answers[hi]), "Input drift")
        changes[k] = len(extra)
    require(len(changes)==160 and Counter(records[k][0] for k,n in changes.items() if n)==
            {"personal":22,"check":133}, "Wrong budget")
    return dict(policy=grade.batch.LOCK, roster=b.fill.sha(hashes), added=changes)


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("root","out","assets"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--save",type=Path)
    options = parser.parse_args()
    info = recover(options)
    print(info["policy"],info["roster"],Counter(info["added"].values()))
    if options.save:
        b.fill.save(options.save,info)
    else:
        require(info==load("allocation_inputs"), "Exposure set changed")
