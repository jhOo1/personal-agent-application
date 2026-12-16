"""Run the held-out comparison with a common four-key quota across stages."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import mixed_run as r

OLD=r.wire
LOCK=r.m.digest([r.LOCK,sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])
Dispatch=r.b.Dispatch


def wire(prompt,payload,cap):
    request=OLD(prompt,payload,cap)
    if prompt==r.m.JUDGE and r.b.fill.ACTIVE==r.queue.JUDGES[0]:
        request.update(thinking={"type":"disabled"})
    return request


class Shared(Dispatch):
    def load_stage(self,name,workers):
        return super().load_stage(name,48)


def confirm(args):
    args.phase="confirm"
    shared=None
    def connect(folder,*,rpm,per_key):
        nonlocal shared
        if shared is None:
            shared=Shared(folder,rpm=rpm,per_key=per_key)
        return shared
    with patch.object(r,"wire",wire),patch.object(r,"LOCK",LOCK),patch.object(r.b,"Dispatch",connect):
        r.main(args)


if __name__=="__main__":
    parser=r.options(ArgumentParser(description=__doc__))
    parser.add_argument("--only",choices=("scope","write"))
    parser.add_argument("--save",type=Path)
    confirm(parser.parse_args())
