"""Independent initial notes for the revision study. No editing or selection on quality."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import mixed_run as r
from mixed_policy import digest,order,SIDES,assignments,JOIN,check_join

NAME="note-draft-v1"
LOCK=digest([r.LOCK,sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])


def initial(i):
    # Balance which side originally holds, within each task-layout family over six blocks.
    layout=r.m.layout(i)
    a=order([0,1,2,3,4,5],"stance",layout)
    return SIDES[a.index(int(i)//8-1)%2]


def main(args):
    tasks={i:assignments(i,x,initial(i)) for i,x in r.scenes("confirm").items()}

    def draft(c,i):
        wire=r.wire(JOIN,tasks[i],8192)
        item=r.validated(c,NAME+"/"+i,"Joint",wire,check_join)
        return dict(note=item)
    with patch.object(r.queue,"LOCK",LOCK),patch.object(r.queue,"NAME",NAME):
        notes=r.queue.stage(args,"draft",r.queue.WRITER,tasks,draft)
    if args.replay and args.save:
        r.b.fill.save(args.save,dict(source=LOCK,notes={i:v["note"] for i,v in notes.items()}))


if __name__=="__main__":
    p=r.options(ArgumentParser(description=__doc__))
    p.add_argument("--save",type=Path)
    main(p.parse_args())
