"""Extract only length and exact bigram similarity, in the published row order."""
from argparse import ArgumentParser
from pathlib import Path
import json

from confirmation_results import require
import intent_run
from support_results import load
from study.replay_fresh import similarity


def extract(archive):
    data,_=intent_run.sampler.sample(archive)
    require(intent_run.sampler.rank(data)==intent_run.DIGEST,"Wrong source pool")
    features=[]
    for row in load("intent")["rows"]:
        question,role,q,h=data[row["label"]]
        require((row["question"],row["role"])==(question,role),"Row order changed")
        sim=similarity(q,h)
        features.append([len(h),sim.numerator,sim.denominator])
    require(len(features)==240,"Incomplete feature table")
    return features


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    args=parser.parse_args()
    require(extract(args.archive)==load("selection_features"),"Wrong features")
    print("240 features checked against original questions")
