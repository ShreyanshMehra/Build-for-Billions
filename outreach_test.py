"""Frozen adjusted tree versus rules on an unseen mobile-outreach generator."""
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import tempfile

import joblib
import evaluation as ev
from boosted_ranker import replay
from outreach_generator import population
from stall_ranker import ADJUSTED, CUTOFFS, inputs
from transfer_test import write


def benchmark(root):
    subprocess.run(["git","diff","--quiet","2d6861b","--","run.py","evaluation.py","boosted_ranker.py",
                    "stall_ranker.py","thresholds.json",str(ADJUSTED),str(CUTOFFS)],check=True)
    model = joblib.load(ADJUSTED)
    cuts = json.loads(CUTOFFS.read_text())
    models = (("tree","tree",cuts["adjusted"]),("rules","rules",cuts["rules"]),
              ("deployed_rules","rules",json.loads(Path("thresholds.json").read_text())["threshold"]))
    jobs = []
    for seed in range(193001,193011):
        paired = None
        for share in (.03,.35):
            rows,truth,users,stalls = population(seed,share)
            assert len(rows)==5000 and len(truth)==200 and len(users)==4800
            if paired is not None:
                assert (truth,users)==paired
            paired = truth,users
            ids,x,rings = replay(rows)
            original,_,_ = ev.replay(rows,.22,.7)
            assert all(k==r["application_id"] and ring==r["ring_id"] and score==r["fraud_score"]
                       for k,ring,score,r in zip(ids,rings,x[:,-3],original,strict=True))
            path = root/f"{seed}-{share}.csv"
            write(path,("application_id","rules","tree","ring_id"),
                  (dict(application_id=k,rules=s,tree=p,ring_id=r) for k,s,p,r in
                   zip(ids,x[:,-3],model.predict_proba(inputs(x))[:,1],rings,strict=True)))
            jobs.append((seed,share,path,truth,users,stalls))
    results = []
    for seed,share,path,truth,users,stalls in jobs:
        pred = ev.read(path)
        groups = defaultdict(list)
        for r in pred:
            k=r["application_id"]
            if k in truth:
                groups[truth[k]].append(k)
        honest_stall = users.keys() & stalls
        labels = [dict(application_id=k,ring_id=str(v)) for k,v in truth.items()]
        for name,col,cut in models:
            review = {r["application_id"] for r in pred if float(r[col])>=cut}
            hits = review & honest_stall
            metrics = ev.metrics(labels,[dict(r,fraud_score=r[col]) for r in pred])
            results.append(dict(seed=seed,stall_share=share,ranker=name,cutoff=cut,
                                caught=len(review & truth.keys()),honest_reviews=len(review & users.keys()),
                                stall_reviews=len(hits),stall_total=len(honest_stall),
                                stall_users_reviewed=len({users[k] for k in hits}),
                                stall_users=len({users[k] for k in honest_stall}),
                                rings_alerted=sum(bool(review.intersection(v)) for v in groups.values()),
                                early_rings=sum(bool(review.intersection(v[:2])) for v in groups.values()),
                                **metrics))
    return results


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        results=benchmark(Path(tmp))
    write(Path("report/outreach-transfer.csv"),results[0].keys(),results)
