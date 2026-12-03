"""Read the registered development four-cell first draws and pair histories of the same task."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
CROSS = HERE.parent / "b2_static_consensus_cross_v1"
PAIRS = HERE.parent / "b2_same_task_delivery_v1"
TRACKS = ("DetailedJudge", "Figure14Judge")
CELLS = ("dynamic_base", "static_base", "dynamic_enhanced", "static_enhanced")
COEFS = {
    "router_base": (1,-1,0,0), "router_enhanced": (0,0,1,-1),
    "downstream_dynamic": (-1,0,1,0), "downstream_static": (0,-1,0,1),
    "router_main": (.5,-.5,.5,-.5), "downstream_main": (-.5,-.5,.5,.5),
    "interaction": (-1,1,1,-1),
}


def replay():
    if not os.getenv("QAMC_SIBLING_FACTORIAL_REPLAY"):
        launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
        original = launcher.read_text()
        marker = 'script="$1/released_comparison.py"'
        assert original.count(marker) == 1
        for key in ("QAMC_SIBLING_FACTORIAL_REPLAY", "QAMC_CONTROLS_REPLAY", "QAMC_GENERATOR_REPLAY",
                    "QAMC_GRADE_REPLAY", "QAMC_FOURTH_CELL"):
            os.environ[key] = "1"
        os.environ["QAMC_SIBLING_FACTORIAL_SCRIPT"] = str(Path(__file__).resolve())
        os.execvp("bash", ["bash","-c",original.replace(marker,'script="$QAMC_SIBLING_FACTORIAL_SCRIPT"'),
                           str(launcher),*sys.argv[1:]])
    assert __debug__

    def guard(event, args):
        if event.startswith("socket.") or event == "subprocess.Popen":
            raise RuntimeError("Development replay requires no network or child process")
        if event == "open" and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            if Path(args[0]).resolve() not in (HERE/"RESULTS.json", HERE/"READOUT.md"):
                raise RuntimeError("Replay attempted to modify the archive")
    sys.addaudithook(guard)
    sys.path.insert(0,str(CROSS))
    with redirect_stdout(StringIO()) as capture:
        cross = run_path(str(CROSS / "run.py"))
        cross["main"]()
    read = cross["s"].read
    assert json.loads(capture.getvalue()) == read(CROSS/"RESULTS.json")
    grading = cross["g"]
    arms = (grading["parent"], grading["static"], grading["candidate"], cross["ARM"])
    assert arms[0]=="GENERAL_ONE" and arms[2]=="CONSENSUS_EMPTY_NATIVE"
    cards = {u:c for u,c in cross["cards"].items() if c["domain"]=="RPEval"}
    assert len(cards)==151
    grades = {**grading["graded"], **{(r["uid"], cross["ARM"]):r for r in read(cross["private"]/"OUTCOMES.json") if r["uid"] in cards}}
    frozen = read(PAIRS/"PAIRED_ROWS.json")
    groups, inputs, rows = {}, {}, []
    for (u,c), orig in zip(sorted(cards.items()), frozen, strict=True):
        family = cross["s"].sha(c["task"])
        inputsig = cross["s"].sha([c["task"],c["sources"]])
        assert orig["family"] == groups.setdefault(family,len(groups)+1)
        assert orig["input_group"] == inputs.setdefault(inputsig,len(inputs)+1)
        assert orig["positions"] == c["positions"] and orig["stratum"]==c["stratum"]
        vals = {}
        for a in arms:
            scores = [cross["s"].native(c,grades[u,a],t) for t in TRACKS]
            vals[a] = [x["primary"] if x is not None else None for x in scores]
            if a in orig["scores"]:
                assert vals[a] == orig["scores"][a]
        selected = set(c["active"])
        assert selected <= {"influence","grounding","expression"}
        route_path = grading["run"]["frozen"]["executed"][u]["ExtensionRoute"]
        route_wire = read(route_path.with_name("request.json"))
        route_receipt = cross["s"].receipt(route_path,route_wire,cross["service"])
        from runtime_core import route, LANES
        try:
            parsed = route(route_receipt["answer"]) if route_receipt["status"]=="OK" else LANES
        except (ValueError, KeyError, TypeError, AttributeError):
            parsed = LANES
        assert selected == set(parsed)
        strict_subset = len(selected)<3
        same_delivery = [grades[u,arms[i]]["answer"]==grades[u,arms[j]]["answer"] for i,j in ((0,1),(2,3))]
        if not strict_subset:
            for i,j in ((0,1),(2,3)):
                assert vals[arms[i]]==vals[arms[j]]
        eligible = all(None not in orig["scores"][a] for a in (arms[2],"RPR_PAPER_FULL"))
        rows.append({"row":len(rows), "task":family, "source":c["group"], "applicable":bool(orig["applicable"]),
                     "input":inputsig, "partial":strict_subset, "eligible":eligible,
                     "same_delivery":same_delivery, "scores":[vals[a] for a in arms],"positions":c["positions"]})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args = parser.parse_args()
    rows = replay()
    output = run_path(str(HERE/"metrics.py"))
    result = output["analyze"](rows, TRACKS, CELLS, COEFS)
    for filename, content in [("RESULTS.json",json.dumps(result,ensure_ascii=False,indent=2)+"\n"),
                              ("READOUT.md",output["markdown"](result))]:
        path = HERE / filename
        if args.write:
            path.write_text(content)
        else:
            assert path.read_text() == content, filename
    print(json.dumps(result["coverage"]))
