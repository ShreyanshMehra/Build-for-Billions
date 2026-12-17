"""Paired test of joins. Count newly mixed memberships even for already-flagged borrowers."""
from collections import defaultdict
from pathlib import Path

from community_generator import population as community
from evaluation import groups, metrics
from fragment_grouping import join_fragments
from outreach_generator import population as outreach
from ring_grouping import score
from transfer_test import write


def related(rows):
    grouped = groups(rows, "ring_id")
    return {k: members for members in grouped.values() for k in members}


def benchmark():
    jobs = []
    for seed in range(229001,229011):
        for source, share in (("outreach",.03),("outreach",.35),("community",.35)):
            if source=="outreach":
                rows,truth,_,_ = outreach(seed,share)
            else:
                rows,labels=community(seed,share)
                truth={k:v[0] for k,v in labels.items()}
            _,before=score(rows)
            after=join_fragments(rows,before)
            assert all(a["application_id"]==b["application_id"] and a["fraud_score"]==b["fraud_score"]
                       for a,b in zip(before,after,strict=True))
            jobs.append((source,seed,share,truth,before,after))
    results=[]
    for source,seed,share,truth,before,after in jobs:
        labels=[dict(application_id=k,ring_id=str(v)) for k,v in truth.items()]
        true=groups(labels,"ring_id")
        old=related(before)
        for name,rs in (("previous",before),("candidate",after)):
            pred=groups(rs,"ring_id")
            current=related(rs)
            newly_mixed=set()
            for k in truth:
                newly_mixed.update(current.get(k,set())-old.get(k,set())-truth.keys())
            foreign_pairs = sum(1 for k,ring in truth.items() for j in current.get(k,set())-old.get(k,set())
                                if j in truth and truth[j]!=ring and k<j)
            newly_grouped_honest = (current.keys()-old.keys())-truth.keys()
            new_honest_associations = sum(bool(current[k]-old.get(k,set())-{k})
                                          for k in current.keys()-truth.keys())
            results.append(dict(source=source,seed=seed,share=share,model=name,
                                exact=sum(s in pred.values() for s in true.values()),
                                newly_mixed_honest=len(newly_mixed),newly_grouped_honest=len(newly_grouped_honest),
                                honest_with_new_neighbors=new_honest_associations,
                                new_cross_ring_pairs=foreign_pairs,**metrics(labels,rs)))
    return results


if __name__=="__main__":
    results=benchmark()
    write(Path("report/fragment-test.csv"),results[0].keys(),results)
