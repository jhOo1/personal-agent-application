"""Exercise the released QAMC-P subprocess on three synthetic tasks with stubbed replies."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

root=Path(__file__).resolve().parent
script=root/"qamc/implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/serve_correspondence.py"


def exercise(query, sources, expected):
    process=subprocess.Popen([sys.executable,"-B",str(script)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    def send(value):
        process.stdin.write(json.dumps(value)+"\n")
        process.stdin.flush()
    stages=[]
    try:
        send(dict(task=dict(query=query,current_context="",facts=[]),sources=sources))
        for line in process.stdout:
            msg=json.loads(line)
            if "result" in msg:
                assert msg["result"]["status"]=="OK" and msg["result"]["answer"]=="Synthetic delivery"
                break
            stage=msg["stage"]
            stages.append(stage)
            assert msg["request"]["model"]=="qwen3.8-flash"
            if stage=="Selector":
                answer=json.dumps(dict(preference_actions=[dict(memory_id="M0",decision="APPLY")],
                                       unresolved_ids=[],use_bounds={"M0":"Use the requested salutation."}))
            elif stage in ("Actor","Writer"):
                if stage=="Actor":
                    assert sources[0]["text"] in msg["request"]["messages"][0]["content"]
                    assert "Use the requested salutation." in msg["request"]["messages"][1]["content"]
                answer="Synthetic delivery"
            else:
                answer="{}"
            send(dict(stage=stage,request_sha256=msg["request_sha256"],status="OK",answer=answer))
        else:
            raise RuntimeError("No terminal response from the generator")
        assert stages==expected,(stages,expected)
    finally:
        process.stdin.close()
        process.stdout.close()
        if process.poll() is None and sys.exc_info()[0] is not None:
            process.terminate()
        if process.wait()!=0 and sys.exc_info()[0] is None:
            raise RuntimeError("Generator returned an error")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scheduled", action="store_true")
    scheduled = parser.parse_args().scheduled
    if scheduled:
        script = script.with_name("serve_scheduled.py")
    exercise("Draft an email to the club.",[dict(memory_id="M0",text="My preferred salutation is Hello.")],["Selector","Actor"])
    exercise("和朋友聚会推荐什么活动？",[dict(memory_id="M0",text="我喜欢读书。")],["Writer"])
    exercise("Explain how a sundial works.",[],["ExtensionRoute","Writer"] if scheduled else ["ExtensionPlan","ExtensionRoute","Writer"])
    print("Exercised correspondence, protected advice and grounded generation through the QAMC-P receipt pipe")
