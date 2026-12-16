"""Experimental shared-stall adaptation. Production rules and graph are unchanged."""
import argparse
import json
import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from boosted_ranker import MODEL, SETTINGS, examples, replay, threshold
import evaluation as ev
from market_generator import population
from transfer_test import write

ADJUSTED = MODEL.with_name("stall-tree.joblib")
CUTOFFS = SETTINGS.with_name("stall-tree.json")


def inputs(x):
    features = x.copy()
    # A lone device match has no independent payout/SIM path. Reuse magnitude
    # remains informative; exact simulator interarrival times are less portable.
    handset_only = (x[:, 0] == 0) & (x[:, 16] == 0) & (x[:, 8] > 0) & (x[:, -1] == 0)
    features[handset_only, 14:16] = 0
    features[handset_only, -3:-1] = 0
    for col in (8, 9, 10, 11, 12):
        features[handset_only, col] = np.floor(np.log2(1 + x[handset_only, col]))
    return features


def data(training):
    yield from examples(training)
    seeds = range(180001,180006) if training else range(181001,181006)
    for seed in seeds:
        for share in (.10,.45):
            rows, truth, _ = population(seed,share)
            ids, x, _ = replay(rows)
            yield x, np.array([k in truth for k in ids])


def train():
    sets = list(data(True))
    model = GradientBoostingClassifier(n_estimators=100,max_depth=3,min_samples_leaf=100,
                                       learning_rate=.06,random_state=72)
    model.fit(np.concatenate([inputs(x) for x,_ in sets]), np.concatenate([y for _,y in sets]))
    val = list(data(False))
    original = joblib.load(MODEL)
    cuts = dict(adjusted=threshold([(model.predict_proba(inputs(x))[:,1],y) for x,y in val]),
                tree_recalibrated=threshold([(original.predict_proba(x)[:,1],y) for x,y in val]),
                rules=threshold([(x[:,-3],y) for x,y in val]))
    joblib.dump(model,ADJUSTED,compress=3)
    CUTOFFS.write_text(json.dumps(cuts,indent=2)+"\n")
    print(cuts)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command",required=True)
    commands.add_parser("train")
    score = commands.add_parser("score")
    score.add_argument("--input",required=True)
    score.add_argument("--output",required=True)
    args = parser.parse_args()
    if args.command == "train":
        train()
    else:
        ids,x,rings = replay(ev.read(args.input))
        scores = joblib.load(ADJUSTED).predict_proba(inputs(x))[:,1]
        write(args.output,("application_id","fraud_score","ring_id"),
              (dict(application_id=k,fraud_score=p,ring_id=r)
               for k,p,r in zip(ids,scores,rings,strict=True)))
