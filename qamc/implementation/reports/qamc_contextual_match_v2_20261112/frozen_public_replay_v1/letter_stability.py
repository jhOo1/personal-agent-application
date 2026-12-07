"""Evaluate paired first-draw sensitivity from anonymous task/profile clusters."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path


def summarize(groups, full_only=False):
    distribution = Counter({0: Fraction(1)})
    rounds = [Counter() for _ in range(3)]
    group_means = []
    task_means = []
    for profile in groups:
        means = []
        for row in profile:
            assert len(row) == 3 and all(x in (-1, 0, 1, None) for x in row)
            observed = [x for x in row if x is not None]
            if not observed or (full_only and len(observed) != 3):
                continue
            for j,x in enumerate(row):
                if x is not None:
                    rounds[j].update(tasks=1, difference=x)
            means.append(Fraction(sum(observed),len(observed)))
            updated = Counter()
            for previous,mass in distribution.items():
                for value in observed:
                    updated[previous + value] += mass / len(observed)
            distribution = updated
        if means:
            group_means.append(sum(means)/len(means))
            task_means.extend(means)
    assert sum(distribution.values()) == 1
    def positive_negative_tied(xs):
        return dict(ahead=sum(x>0 for x in xs), tied=sum(x==0 for x in xs), behind=sum(x<0 for x in xs))
    return dict(tasks=len(task_means), profiles=len(group_means), rounds=rounds,
                task_directions=positive_negative_tied(task_means), profile_directions=positive_negative_tied(group_means),
                task_equal_difference_pp=float(100*sum(task_means)/len(task_means)),
                profile_equal_difference_pp=float(100*sum(group_means)/len(group_means)),
                one_observed_draw_per_task={name:float(sum(p for k,p in distribution.items() if (k>0)-(k<0)==sign))
                                            for name,sign in (("ahead",1),("tied",0),("behind",-1))})


if __name__ == "__main__":
    data=json.loads(Path(__file__).with_name("letter_repeats.json").read_text())
    assert sum(map(len,data))==31 and len(data)==8
    all_available=summarize(data)
    assert sum(r["tasks"] for r in all_available["rounds"])==75
    assert sum(r["difference"] for r in all_available["rounds"])==47-45
    print(json.dumps(dict(available=all_available,complete_triples=summarize(data,True)),indent=2))
