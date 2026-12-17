"""Run or resume the frozen, paired correspondence study."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import json

from dispatch_crossed import NAME, MODELS, ARMS, digest, panel, analyze

LOCK = "2d11af440ffa2d7ae924beddb38572b5200c3edb3e0fd889bd4c108aee28de33"


def main():
    cli = ArgumentParser()
    cli.add_argument("private", type=Path)
    flags = cli.add_mutually_exclusive_group()
    flags.add_argument("--live", action="store_true")
    flags.add_argument("--replay", action="store_true")
    cfg = cli.parse_args()
    folder = Path(__file__).parent
    cases = panel(folder)
    lock = digest([NAME, MODELS, ARMS, cases, 1.0, 16384])
    print("Locked", lock, len(cases), flush=True)
    if not (cfg.live or cfg.replay):
        return
    assert lock == LOCK
    from ds_full_run import roster, WRITER
    from rp_gate_run import Checked, QWEN
    args, *_ = roster(cfg.private)
    import note_run
    from paired_jobs import b, ask
    args.live, args.replay, args.expected_slots = cfg.live, cfg.replay, 5
    sha, queue = b.fill.sha, note_run.r.queue
    assert MODELS == (QWEN, WRITER)
    class Dispatch(note_run.Dispatch):
        def __init__(self,folder,*,rpm,per_key):
            super().__init__(folder,rpm=20,per_key=12,fifth_api_key=None)
            assert len(self.request_counts)==5 and self.ceiling<=12
        def load_stage(self,name,workers):
            super().load_stage(name,60)
            return 60
    shared=None
    def dispatch(folder,*,rpm,per_key):
        nonlocal shared
        if shared is None:
            shared=Dispatch(folder,rpm=rpm,per_key=per_key)
        return shared
    def run(label,model,packets):
        def generate(c,k):
            assert b.fill.ACTIVE==model
            extra=("deepseek-flash-ascend-smg-pd",) if model=="deepseek-flash" else ()
            prompt=packets[k]
            text=ask(Checked(c,model,response_ids=extra),NAME+"/call/"+sha(prompt),"Writer",prompt)
            return dict(request=sha(prompt),text=text)
        with patch.object(queue.b,"Dispatch",dispatch),patch.object(queue,"NAME",NAME),patch.object(queue,"LOCK",lock):
            results=queue.stage(args,label+"-"+model,model,{k:sha(v) for k,v in sorted(packets.items(),key=lambda item:sha([NAME,item[0]]))},generate)
        if cfg.live or cfg.replay:
            assert set(results)==set(packets)
            assert all(results[k]["request"]==sha(v) for k,v in packets.items())
        return results
    report = {}
    for model in MODELS:
        # The transport requires its source marker and replaces it with ACTIVE.
        # Checked verifies the dispatched model and the normalized request.
        packets = {k:dict(model=b.fill.SOURCE, temperature=1.0, max_tokens=16384,
                          messages=[dict(role="user", content=v[0])]) for k,v in cases.items()}
        answers = run("write", model, packets)
        report[model] = {i: answers[i]["text"] for i in sorted(packets)}
    if cfg.replay:
        payload = dict(digest=lock, results=report)
        (folder/"dispatch_outputs.json").write_text(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                                          indent=1)+"\n", encoding="utf8")
        print(json.dumps(analyze(folder)))


if __name__ == "__main__":
    main()
