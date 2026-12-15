"""Run the third-generator comparison with python community_test.py."""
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


def compare(root):
    for model, revision, script, _ in MODELS:
        folder = root / model
        folder.mkdir()
        for file in (script, "thresholds.json"):
            (folder / file).write_bytes(subprocess.check_output(["git", "show", f"{revision}:{file}"]))
    jobs = []
    for seed in range(115001, 115006):
        for share in (.05, .35):
            folder = root / f"{seed}-{share}"
            folder.mkdir()
            rows, truth = population(seed, share)
            write(folder / "applications.csv", rows[0].keys(), rows)
            for model, _, script, _ in MODELS:
                subprocess.run([sys.executable, root / model / script, "--input", folder / "applications.csv",
                                "--output", folder / f"{model}.csv"], check=True)
            jobs.append((seed, share, folder, truth))
    results = []
    for seed, share, folder, truth in jobs:
        apps = ev.indexed(ev.read(folder / "applications.csv"))
        assert len(apps) == 5000 and len(truth) == 200 and truth.keys() <= apps.keys()
        labels = [dict(application_id=k, ring_id=v[0]) for k, v in truth.items()]
        for model, _, _, cutoff in MODELS:
            rows = ev.read(folder / f"{model}.csv")
            assert ev.indexed(rows).keys() == apps.keys()
            honest = [float(r["fraud_score"]) for r in rows if r["application_id"] not in truth]
            results.append(dict(seed=seed, desk_share=share, model=model, **ev.metrics(labels, rows),
                                honest_review_rate=sum(s >= cutoff for s in honest) / len(honest)))
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        results = compare(Path(directory))
    write(Path("report/community-test.csv"), results[0].keys(), results)
