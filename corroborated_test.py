"""Evaluate all three group exports on matched, previously unused shift seeds."""
from pathlib import Path
from corroborated_grouping import join
from shift_transfer import population
from fragment_grouping import join_fragments
from ring_grouping import score
from evaluation import groups, metrics
from transfer_test import write


def benchmark():
    jobs=[]
    for seed in range(252001,252011):
        for share in (.03,.35):
            rows,truth=population(seed,share)
            _,base=score(rows)
            jobs.append((seed,share,truth,base,join_fragments(rows,base),join(rows,base)))
    results=[]
    for seed,share,truth,base,loose,strict in jobs:
        labels=[dict(application_id=k,ring_id=v) for k,v in truth.items()]
        rings=groups(labels,"ring_id")
        exact={}
        for name,rs in (("base",base),("swap",loose),("corroborated",strict)):
            assert [(r["application_id"],r["fraud_score"]) for r in rs]==[(r["application_id"],r["fraud_score"]) for r in base]
            pred=groups(rs,"ring_id")
            neighbors={k:p for p in pred.values() for k in p}
            if name=="base":
                old=neighbors
            exact[name]={g for g,m in rings.items() if m in pred.values()}
            mixed=set()
            for k in truth:
                mixed.update(neighbors.get(k,set())-old.get(k,set())-truth.keys())
            added=sum(bool(neighbors[k]-old.get(k,set())-{k}) for k in neighbors.keys()-truth.keys())
            gains=exact.get("swap",set())-exact["base"]
            results.append(dict(seed=seed,share=share,model=name,exact=len(exact[name]),
                                swap_gains_retained=len(gains & exact[name]),original_exact_lost=len(exact["base"]-exact[name]),
                                honest_new_neighbors=added,new_honest_in_true_groups=len(mixed),
                                **metrics(labels,rs)))
    return results


if __name__=="__main__":
    result=benchmark()
    write(Path("report/corroborated-joins.csv"),result[0].keys(),result)
