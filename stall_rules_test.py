"""Compare the frozen rule candidate and incumbent on fresh paired populations."""
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluation import metrics, read
from outreach_generator import population
from outreach_rules import OutreachDetector
from run import Detector
from transfer_test import write


def compare(root):
    jobs = []
    for seed in range(204001, 204011):
        for share in (.03, .35):
            rows, rings, users, stalls = population(seed, share)
            folder = root / f"{seed}-{share}"
            folder.mkdir()
            ordered = sorted(rows, key=lambda r: (r["ts"], r["application_id"]))
            memberships = []
            for cls in (Detector, OutreachDetector):
                detector = cls(.22, .7)
                events = []
                for _, batch in groupby(ordered, lambda r: r["ts"]):
                    events.extend(detector.batch(list(batch)))
                scores = [dict(application_id=e["application_id"], fraud_score=e["fraud_score"],
                               ring_id=detector.membership(e["application_id"])) for e in events]
                write(folder / (cls.__name__ + ".csv"), scores[0].keys(), scores)
                memberships.append([(e["evidence"], e["ring_id"], e["merges"], s["ring_id"])
                                    for e, s in zip(events, scores, strict=True)])
            assert memberships[0] == memberships[1]
            jobs.append((folder,seed,share,rings,users,stalls))
    results = []
    for folder,seed,share,rings,users,stalls in jobs:
        labels = [dict(application_id=k,ring_id=str(v)) for k,v in rings.items()]
        original_alerted = set()
        for name in ("Detector","OutreachDetector"):
            scores = read(folder / (name + ".csv"))
            assert {r["application_id"] for r in scores} == rings.keys() | users.keys()
            reviewed = {r["application_id"] for r in scores if float(r["fraud_score"]) >= .22}
            ordered = defaultdict(list)
            for r in scores:
                k = r["application_id"]
                if k in rings:
                    ordered[rings[k]].append(k)
            alerted = {rings[k] for k in reviewed & rings.keys()}
            if name=="Detector":
                original_alerted = alerted
            results.append(dict(seed=seed,share=share,model=name,
                                stall_users_reviewed=len({users[k] for k in reviewed & users.keys() & stalls}),
                                stall_users=len({users[k] for k in users.keys() & stalls}),
                                honest_reviews=len(reviewed & users.keys()), caught=len(reviewed & rings.keys()),
                                rings_alerted=len(alerted), lost_rings=len(original_alerted-alerted),
                                early_rings=sum(bool(reviewed.intersection(ids[:2])) for ids in ordered.values()),
                                **metrics(labels,scores)))
    return results


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        results = compare(Path(directory))
    write(Path("report/stall-rules.csv"),results[0].keys(),results)
