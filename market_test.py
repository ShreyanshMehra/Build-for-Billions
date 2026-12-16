"""Frozen fourth-generator experiment. Run from the repository root."""
from collections import defaultdict
import json
from pathlib import Path
import tempfile

import joblib
import evaluation as ev
from boosted_ranker import replay, MODEL, SETTINGS
from market_generator import population
from transfer_test import write


def benchmark(folder):
    model = joblib.load(MODEL)
    cuts = json.loads(SETTINGS.read_text())
    cuts["deployed_rules"] = json.loads(Path("thresholds.json").read_text())["threshold"]
    jobs = []
    for seed in range(173001,173011):
        for share in (.10,.45):
            rows, truth, assisted = population(seed,share)
            ids,x,rings = replay(rows)
            control,_,_ = ev.replay(rows,cuts["deployed_rules"],.70)
            control = ev.indexed(control)
            assert len(control)==len(set(ids))==5000
            assert all(control[k]["ring_id"]==r and control[k]["fraud_score"]==s
                       for k,r,s in zip(ids,rings,x[:,-3],strict=True))
            path = folder/f"{seed}-{share}.csv"
            write(path,("application_id","rules","tree","ring_id"),
                  (dict(application_id=k,rules=s,tree=t,ring_id=r)
                   for k,s,t,r in zip(ids,x[:,-3],model.predict_proba(x)[:,1],rings,strict=True)))
            jobs.append((path,truth,assisted,seed,share))
    results = []
    for path,truth,assisted,seed,share in jobs:
        pred = ev.read(path)
        assert len(truth)==240
        groups = defaultdict(list)
        for r in pred:  # chronological export
            k = r["application_id"]
            if k in truth:
                groups[truth[k]].append(k)
        labels = [dict(application_id=k,ring_id=str(v)) for k,v in truth.items()]
        for name,cut in cuts.items():
            score = "rules" if name=="deployed_rules" else name
            reviewed = {r["application_id"] for r in pred if float(r[score])>=cut}
            honest = reviewed-truth.keys()
            assisted_honest = assisted-truth.keys()
            m = ev.metrics(labels,[dict(r,fraud_score=r[score]) for r in pred])
            results.append(dict(seed=seed,stall_share=share,ranker=name,cutoff=cut,
                                caught=len(reviewed & truth.keys()),honest_reviews=len(honest),
                                assisted_reviews=len(honest & assisted_honest),assisted_total=len(assisted_honest),
                                early_rings=sum(any(k in reviewed for k in ks[:2]) for ks in groups.values()),**m))
    return results


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as directory:
        data = benchmark(Path(directory))
    write(Path("report/market-tree.csv"),data[0].keys(),data)
