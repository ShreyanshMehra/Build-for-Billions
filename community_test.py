"""Run the third-generator comparison with python community_test.py."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import evaluation as ev
from community_generator import population
from transfer_test import write

MODELS = (("previous", "f19ca4f", "run.py", .25),
          ("revised", "003d8aa", "run.py", .25),
          ("baseline", "f19ca4f", "baseline.py", .90))


def compare(root, models=MODELS, seeds=range(115001, 115006), verify_replay=False, recovery=False):
    for model, revision, script, _ in models:
        folder = root / model
        folder.mkdir()
        for file in (script, "thresholds.json"):
            (folder / file).write_bytes(subprocess.check_output(["git", "show", f"{revision}:{file}"]))
    jobs = []
    for seed in seeds:
        for share in (.05, .35):
            folder = root / f"{seed}-{share}"
            folder.mkdir()
            rows, truth = population(seed, share)
            write(folder / "applications.csv", rows[0].keys(), rows)
            for model, _, script, _ in models:
                extra = ["--events", folder / f"{model}.jsonl"] if verify_replay and script == "run.py" else []
                subprocess.run([sys.executable, root / model / script, "--input", folder / "applications.csv",
                                "--output", folder / f"{model}.csv", *extra], check=True)
            jobs.append((seed, share, folder, truth))
    results = []
    for seed, share, folder, truth in jobs:
        apps = ev.indexed(ev.read(folder / "applications.csv"))
        assert len(apps) == 5000 and len(truth) == 200 and truth.keys() <= apps.keys()
        labels = [dict(application_id=k, ring_id=v[0]) for k, v in truth.items()]
        if recovery:
            def flagged(name, cutoff):
                return {r["application_id"] for r in ev.read(folder / f"{name}.csv")
                        if float(r["fraud_score"]) >= cutoff and r["application_id"] in truth}
            lost = flagged("original", .25) - flagged("previous", .25)
        if verify_replay:
            with (folder / "previous.jsonl").open() as old, (folder / "revised.jsonl").open() as new:
                for left, right in zip(old, new, strict=True):
                    before, after = json.loads(left), json.loads(right)
                    for key in ("review", "fraud_score"):
                        before.pop(key)
                        after.pop(key)
                    assert before == after, "Investigation history changed"
            def membership(model):
                return {r["application_id"]: r["ring_id"] for r in ev.read(folder / f"{model}.csv")}
            assert membership("previous") == membership("revised")
        for model, _, _, cutoff in models:
            rows = ev.read(folder / f"{model}.csv")
            assert ev.indexed(rows).keys() == apps.keys()
            honest = [float(r["fraud_score"]) for r in rows if r["application_id"] not in truth]
            results.append(dict(seed=seed, desk_share=share, model=model, **ev.metrics(labels, rows),
                                honest_review_rate=sum(s >= cutoff for s in honest) / len(honest),
                                frozen_recall=sum(float(r["fraud_score"]) >= cutoff for r in rows
                                                  if r["application_id"] in truth) / len(truth)))
            if recovery:
                results[-1].update(lost=len(lost), recovered=len(flagged(model, cutoff) & lost))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--handset-discount", action="store_true")
    parser.add_argument("--recovery", action="store_true")
    args = parser.parse_args()
    discount = args.handset_discount
    with tempfile.TemporaryDirectory() as directory:
        if args.recovery:
            models = (("original", "003d8aa", "run.py", .25),
                      ("previous", "867a4c0", "run.py", .25),
                      ("revised", "57bb24b", "run.py", .22), MODELS[-1])
            results = compare(Path(directory), models, range(146001, 146011), verify_replay=True, recovery=True)
        elif discount:
            models = (("previous", "003d8aa", "run.py", .25),
                      ("revised", "867a4c0", "run.py", .25), MODELS[-1])
            results = compare(Path(directory), models, range(125001, 125011), verify_replay=True)
        else:
            results = compare(Path(directory))
    name = "desk-recovery" if args.recovery else "handset-discount" if discount else "community-test"
    write(Path("report") / f"{name}.csv", results[0].keys(), results)
