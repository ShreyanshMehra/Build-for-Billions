"""Reproduce the missed-ring audit and frozen fresh-seed comparison."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import evaluation as ev
import generate
from outreach_generator import population
from ring_grouping import score
from transfer_test import write


def audit(scores, labels):
    predicted = ev.groups(scores, "ring_id").values()
    truth = ev.groups(labels, "ring_id")
    positives = set().union(*truth.values())
    for ring, members in truth.items():
        parts = [p for p in predicted if p & members]
        best = max((len(p & members)/len(p | members) for p in parts), default=0)
        if best < .5:
            outsiders = set().union(*parts) - members
            yield dict(ring=ring, members=len(members), parts=len(parts), outsiders=len(outsiders),
                       honest_outsiders=len(outsiders-positives), unassigned=len(members-set().union(*parts)),
                       best_overlap=best)


def run(root):
    misses, jobs = [], []
    for seed in range(204001,204011):
        rows, truth, _, _ = population(seed,.03)
        original, _, _ = ev.replay(rows,.22,.70)
        labels = [dict(application_id=k,ring_id=str(r)) for k,r in truth.items()]
        misses.extend(dict(seed=seed,**item) for item in audit(original,labels))
    for seed in range(217001,217011):
        for share in (.03,.35):
            rows,truth,_,_ = population(seed,share)
            labels = [dict(application_id=k,ring_id=str(r)) for k,r in truth.items()]
            jobs.append((seed,str(share),*score(rows),labels))
        if seed < 217004:
            generate.SEEDS["submission"] = seed
            generate.generate("submission",root)
            folder = root/"submission"
            jobs.append((seed,"submission",*score(ev.read(folder/"applications.csv")),ev.read(folder/"labels.csv")))
    results = []
    for seed, mix, before, after, labels in jobs:
        assert all((a["application_id"],a["fraud_score"]) == (b["application_id"],b["fraud_score"])
                   for a,b in zip(before,after,strict=True))
        true = ev.groups(labels,"ring_id")
        for name,rows in (("original",before),("revised",after)):
            pred = ev.groups(rows,"ring_id")
            exact = sum(any(p==t for p in pred.values()) for t in true.values())
            results.append(dict(seed=seed,mix=mix,version=name,predicted_groups=len(pred),
                                exact=exact,**ev.metrics(labels,rows)))
    return misses,results


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        misses,results=run(Path(tmp))
    for filename,data in (("missed-ring-audit",misses),("ring-grouping",results)):
        write(Path("report")/(filename+".csv"),data[0].keys(),data)
