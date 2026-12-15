"""Experimental arrival-time ranker. Train or score using the CLI below."""
import argparse
import json
from datetime import datetime
from itertools import groupby
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier

import evaluation as ev
from community_generator import population
from run import Detector, FIELDS, retry
from transfer_generator import generate as households
from transfer_test import write

MODEL = Path("models/arrival-tree.joblib")
SETTINGS = Path("models/arrival-tree.json")


def replay(rows):
    d = Detector(**json.loads(Path("thresholds.json").read_text()))
    features, events = [], []
    clock = lambda row: datetime.fromisoformat(row["ts"])
    for now, arrivals in groupby(sorted(rows, key=lambda r: (clock(r), r["application_id"])), clock):
        batch = list(arrivals)
        vectors = []
        for row in batch:
            vector = []
            for field in FIELDS:
                prior = [d.rows[k] for k in d.index[field].get(row[field], ())]
                different = [p for p in prior if not retry(row, p)]
                ages = [(now - clock(p)).total_seconds() for p in different]
                vector.extend([len(prior), len(different), len(prior) - len(different),
                               len({p["dob"] for p in different}),
                               len({p["payout_account_hash"] for p in prior}),
                               len({p["device_id"] for p in prior}),
                               sum(a <= 86400 for a in ages), np.log1p(min(ages)) if ages else -1])
            vectors.append(vector)
        for vector, event in zip(vectors, d.batch(batch), strict=True):
            vector.extend([event["fraud_score"], event["cluster_score"],
                           int(any("supporting_field" in link for link in event["evidence"]))])
            features.append(vector)
            events.append(event)
    ids = [e["application_id"] for e in events]
    return ids, np.asarray(features), [d.membership(k) for k in ids]


def datasets(training):
    base = Path("populations") / ("development" if training else "validation")
    yield ev.read(base/"applications.csv"), set(ev.indexed(ev.read(base/"labels.csv")))
    for seed in (range(160001,160005) if training else range(161001,161005)):
        for generator, share in ((population,.05),(population,.35),(households,.20),(households,.85)):
            rows, truth = generator(seed,share)
            yield rows, set(truth)


def examples(training):
    for rows, truth in datasets(training):
        ids, x, _ = replay(rows)
        yield x, np.array([k in truth for k in ids])


def threshold(validation):
    # One common inclusive cutoff, strictly below 2% honest reviews in every
    # validation population. Among recall ties prefer fewer reviews.
    floor = max(np.sort(scores[~labels])[::-1][int(np.ceil(.02 * (~labels).sum()))-1]
                for scores, labels in validation)
    positive = np.concatenate([scores[labels] for scores,labels in validation])
    feasible = positive[positive > floor]
    return float(min(feasible)) if feasible.size else float(np.nextafter(floor,np.inf))


def train():
    data = list(examples(True))
    model = GradientBoostingClassifier(n_estimators=80, max_depth=3, min_samples_leaf=80,
                                       learning_rate=.06, random_state=72)
    model.fit(np.concatenate([x for x,y in data]),np.concatenate([y for x,y in data]))
    valid = list(examples(False))
    settings = dict(tree=threshold([(model.predict_proba(x)[:,1],y) for x,y in valid]),
                    rules=threshold([(x[:,-3],y) for x,y in valid]))
    MODEL.parent.mkdir(exist_ok=True)
    joblib.dump(model,MODEL,compress=3)
    SETTINGS.write_text(json.dumps(settings,indent=2)+"\n")
    print(settings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    cmd = parser.add_subparsers(dest="command",required=True)
    cmd.add_parser("train")
    score = cmd.add_parser("score")
    score.add_argument("--input",required=True,type=Path)
    score.add_argument("--output",required=True,type=Path)
    args = parser.parse_args()
    if args.command == "train":
        train()
    else:
        ids,x,rings = replay(ev.read(args.input))
        values = joblib.load(MODEL).predict_proba(x)[:,1]
        write(args.output,("application_id","fraud_score","ring_id"),
              (dict(application_id=k,fraud_score=s,ring_id=r) for k,s,r in zip(ids,values,rings)))
