"""PS-02 evaluator. Labels are consumed only by offline evaluation."""
import argparse
import csv
import json
import math
import statistics
import time
from collections import defaultdict
from pathlib import Path


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def indexed(rows):
    result = {r["application_id"]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate application IDs")
    return result


def groups(rows, key):
    result = defaultdict(set)
    for r in rows:
        if r[key]:
            result[r[key]].add(r["application_id"])
    return dict(result)


def metrics(labels, scores):
    truth = groups(labels, "ring_id")
    positives = set().union(*truth.values()) if truth else set()
    pred = indexed(scores)
    if not positives <= pred.keys():
        raise ValueError("Missing labelled predictions")
    values = {k: float(v["fraud_score"]) for k, v in pred.items()}
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in values.values()):
        raise ValueError("Invalid score")
    neg = sorted((s for k, s in values.items() if k not in positives), reverse=True)
    threshold = neg[math.floor(.02 * len(neg))] if neg else -1
    rec = sum(values[k] > threshold for k in positives) / len(positives) if positives else 0
    predicted = groups(scores, "ring_id")
    def matches(a, b):
        return len(a & b) / len(a | b) >= .5
    rp = sum(any(matches(p, t) for t in truth.values()) for p in predicted.values()) / len(predicted) if predicted else 0
    rr = sum(any(matches(p, t) for p in predicted.values()) for t in truth.values()) / len(truth) if truth else 0
    return dict(recall_at_2pct_fpr=rec, ring_precision=rp, ring_recall=rr,
                weighted_score=50*rec+25*rp+25*rr)


def report(labels, scores, events, journeys):
    s = indexed(scores)
    positives = {r["application_id"] for r in labels}
    if not positives <= s.keys():
        raise ValueError("Missing predictions")
    e = indexed(events)
    j = indexed(journeys)
    honest = set(s) - positives
    reviews = {k for k, v in e.items() if v["review"]}
    if set(e) != set(s):
        raise ValueError("Event IDs differ from predictions")
    family = {}
    for ring, members in groups(labels, "ring_id").items():
        fams = {j[k]["family"] for k in members}
        if len(fams) != 1:
            raise ValueError("Ring spans families")
        fam = next(iter(fams))
        entry = family.setdefault(fam, dict(rings=0, recovered=0, first_alert_positions=[]))
        entry["rings"] += 1
        predicted = groups(scores, "ring_id")
        if any(len(members & p)/len(members | p) >= .5 for p in predicted.values()):
            entry["recovered"] += 1
        ordered = sorted(members, key=lambda k: (e[k]["ts"], k))
        entry["first_alert_positions"].append(next((i for i,k in enumerate(ordered, 1) if k in reviews), None))
    look = {k for k,v in j.items() if v.get("journey") not in (None, "ordinary", "ring") and k in honest}
    return dict(**metrics(labels, scores), honest_reviews_per_1000=1000*len(reviews & honest)/len(honest) if honest else 0,
                lookalike_review_rate=len(reviews & look)/len(look) if look else 0, families=family)


def select_application_threshold(values, positives):
    """Inclusive threshold. Select maximal recall under 2% honest review rate."""
    negatives = set(values) - set(positives)
    candidates = sorted(set(values.values()), reverse=True) + [math.inf]
    feasible = []
    for t in candidates:
        flagged = {k for k,v in values.items() if v >= t}
        if len(flagged & negatives) <= .02 * len(negatives):
            feasible.append((len(flagged & set(positives)), -len(flagged), t))
    return max(feasible)[2]


def select_cluster_threshold(labels, candidates):
    """Candidates maps threshold to full score rows with corresponding ring IDs."""
    def objective(item):
        threshold, rows = item
        m = metrics(labels, rows)
        return ((m["ring_precision"]+m["ring_recall"])/2,
                -sum(bool(r["ring_id"]) for r in rows), threshold)
    return max(candidates.items(), key=objective)[0]


def check_split(directory):
    p = Path(directory)
    manifest = json.loads((p/"manifest.json").read_text(encoding="utf-8"))
    import hashlib
    for name, digest in manifest["hashes"].items():
        actual = hashlib.sha256((p/name).read_bytes()).hexdigest()
        if actual != digest:
            raise ValueError(f"Hash mismatch: {name}")
    apps = indexed(read(p/"applications.csv"))
    labels = indexed(read(p/"labels.csv"))
    journeys = indexed(read(p/"journeys.csv"))
    if not labels.keys() <= apps.keys() or journeys.keys() != apps.keys():
        raise ValueError("Split ID mismatch")
    return manifest


def latency(command, input_path, output_path, repeats=3):
    """End-to-end batch runtime per application, including process and CSV overhead."""
    import subprocess
    import platform
    n = len(read(input_path))
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        subprocess.run([*command, "--input", str(input_path), "--output", str(output_path)], check=True)
        times.append((time.perf_counter()-start)*1000/n)
    return dict(hardware=platform.platform(), processor=platform.processor(),
                batch_mean_ms_per_application=times, note="Batch averages are not arrival p95")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--labels", required=True)
    p.add_argument("--scores", required=True)
    p.add_argument("--journeys")
    p.add_argument("--events")
    a = p.parse_args()
    labels, scores = read(a.labels), read(a.scores)
    result = report(labels, scores, [json.loads(l) for l in Path(a.events).read_text(encoding="utf-8").splitlines() if l], read(a.journeys)) if a.events and a.journeys else metrics(labels, scores)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

def replay(rows, threshold, cluster_threshold, timed=False):
    from run import Detector
    from datetime import datetime
    detector = Detector()
    detector.threshold = threshold
    detector.cluster_threshold = cluster_threshold
    rows = sorted(rows, key=lambda r: (datetime.fromisoformat(r["ts"]), r["application_id"]))
    events, durations = [], []
    i = 0
    while i < len(rows):
        j = i+1
        while j < len(rows) and rows[j]["ts"] == rows[i]["ts"]:
            j += 1
        start = time.perf_counter_ns()
        events.extend(detector.batch(rows[i:j]))
        elapsed = (time.perf_counter_ns()-start)/1e6
        if timed:
            durations.extend([elapsed/(j-i)]*(j-i))
        i = j
    scores = [dict(application_id=e["application_id"], fraud_score=e["fraud_score"],
                   ring_id=detector.membership(e["application_id"])) for e in events]
    return scores, events, durations


def calibrate(directory):
    p = Path(directory)
    manifest = check_split(p)
    if manifest["split"] != "validation":
        raise ValueError("Threshold selection requires validation split")
    apps, labels = read(p/"applications.csv"), read(p/"labels.csv")
    positives = {r["application_id"] for r in labels}
    scores, _, _ = replay(apps, 0.65, 0.60)
    threshold = select_application_threshold({r["application_id"]:r["fraud_score"] for r in scores}, positives)
    # Infinite threshold means no reviews. Persist a finite threshold above the score range.
    if math.isinf(threshold):
        threshold = 1.0001
    candidates = {}
    for cluster in (0.40, 0.50, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 1.0):
        candidates[cluster] = replay(apps, threshold, cluster)[0]
    cluster = select_cluster_threshold(labels, candidates)
    return dict(threshold=threshold, cluster_threshold=cluster)


def benchmark(directory, threshold, cluster_threshold):
    import platform
    import subprocess
    _, _, durations = replay(read(Path(directory)/"applications.csv"), threshold, cluster_threshold, True)
    ordered = sorted(durations)
    try:
        cpu = subprocess.check_output(["powershell", "-NoProfile", "-Command",
            "(Get-CimInstance Win32_Processor).Name"], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        cpu = platform.processor()
    return dict(platform=platform.platform(), processor=cpu, applications=len(ordered),
                p95_ms=ordered[max(0, math.ceil(.95*len(ordered))-1)],
                target_ms=50, note="Batch processing time apportioned equally to simultaneous arrivals")


