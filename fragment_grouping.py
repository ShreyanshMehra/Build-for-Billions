"""Retrospective grouping candidate for independently corroborated device pairs."""
import argparse
from collections import defaultdict
from itertools import combinations

from evaluation import read
from ring_grouping import score
from run import profile
from transfer_test import write


def join_fragments(rows, scores):
    visits = defaultdict(list)
    devices = defaultdict(set)
    existing = defaultdict(set)
    labels = {r["application_id"]: r["ring_id"] for r in scores}
    for row in rows:
        device = row["device_id"]
        identity = (profile(row), row["sim_hash"], row["payout_account_hash"])
        key = row["application_id"]
        visits[device].append((key, identity))
        devices[identity].add(device)
        if labels[key]:
            existing[labels[key]].add(key)

    # Only consider exclusive two-device movements. Public handsets and a
    # borrower who used many devices provide ambiguous joining evidence.
    small = {d for d, entries in visits.items() if len({i[-1] for _, i in entries}) <= 6}
    crossings = defaultdict(set)
    for identity, used in devices.items():
        if len(used) == 2 and used <= small:
            pair = tuple(sorted(used))
            crossings[pair].add(identity)
    candidates = []
    for pair, witnesses in crossings.items():
        if not any(a[0] != b[0] and a[1] != b[1] and a[2] != b[2]
                   for a,b in combinations(witnesses,2)):
            continue
        members = {k for device in pair for k, identity in visits[device]
                   if identity in witnesses}
        touched = {labels[k] for k in members if labels[k]}
        if touched and all(existing[group] <= members for group in touched):
            candidates.append((members, min(touched)))
    # Overlap between two proposed device pairs makes the attribution ambiguous.
    seen, ambiguous = set(), set()
    for members, _ in candidates:
        ambiguous.update(seen & members)
        seen.update(members)
    for members, label in candidates:
        if not members & ambiguous:
            for key in members:
                labels[key] = label
    return [dict(r, ring_id=labels[r["application_id"]]) for r in scores]


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    rows=read(args.input)
    _,before=score(rows)
    write(args.output,("application_id","fraud_score","ring_id"),join_fragments(rows,before))
