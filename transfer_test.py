"""Reproduce the frozen comparison with python transfer_test.py."""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import evaluation as ev
from transfer_generator import FIELDS, generate

FROZEN = "397f02b9a7a13b9ca4ab8e726043605f6e096bbf"
SEEDS = range(94101, 94106)


def write(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def compare(root):
    for name in ("run.py", "thresholds.json", "baseline.py"):
        (root / name).write_bytes(subprocess.check_output(["git", "show", f"{FROZEN}:{name}"]))
    jobs = []
    for seed in SEEDS:
        for sharing in (.20, .85):
            folder = root / f"{seed}-{sharing}"
            folder.mkdir()
            rows, truth = generate(seed, sharing)
            write(folder / "applications.csv", FIELDS, rows)
            for model in ("run", "baseline"):
                subprocess.run([sys.executable, root / f"{model}.py", "--input",
                                folder / "applications.csv", "--output", folder / f"{model}.csv"],
                               check=True)
            jobs.append((seed, sharing, folder, truth))
    results, families = [], []
    for seed, sharing, folder, truth in jobs:
        apps = ev.indexed(ev.read(folder / "applications.csv"))
        assert len(apps) == 5000 and len(truth) == 250 and truth.keys() <= apps.keys()
        labels = [dict(application_id=k, ring_id=r) for k, (r, _) in truth.items()]
        for model, cutoff in (("run", .25), ("baseline", .90)):
            rows = ev.read(folder / f"{model}.csv")
            assert ev.indexed(rows).keys() == apps.keys()
            negatives = [float(r["fraud_score"]) for r in rows if r["application_id"] not in truth]
            budget_cutoff = sorted(negatives, reverse=True)[int(.02 * len(negatives))]
            scores = {r["application_id"]: float(r["fraud_score"]) for r in rows}
            key = dict(seed=seed, sharing=sharing, model=model)
            results.append(dict(**key, **ev.metrics(labels, rows),
                                honest_review_rate=sum(s >= cutoff for s in negatives)/len(negatives)))
            for family in sorted({f for _, f in truth.values()}):
                members = [k for k, (_, f) in truth.items() if f == family]
                families.append(dict(**key, family=family, members=len(members),
                                     caught=sum(scores[k] > budget_cutoff for k in members)))
    return results, families


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        results, families = compare(Path(temp))
    for name, rows in (("transfer-scores", results), ("transfer-families", families)):
        write(Path("report") / f"{name}.csv", rows[0].keys(), rows)
