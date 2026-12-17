"""Candidate retrospective investigator groups with high-degree handset links removed."""
import argparse
from collections import defaultdict
from datetime import datetime
from itertools import groupby

from evaluation import read
from outreach_rules import OutreachDetector
from transfer_test import write


def score(rows):
    ordered = sorted(rows, key=lambda r: (datetime.fromisoformat(r["ts"]), r["application_id"]))
    accounts = defaultdict(set)
    for row in ordered:
        accounts[row["device_id"]].add(row["payout_account_hash"])
    # The original arrival graph owns all review decisions. Only the final
    # investigation export uses evidence about sharing observed later.
    shared = {device for device, payouts in accounts.items() if len(payouts) >= 8}
    live = OutreachDetector(.22, .70)
    investigation = OutreachDetector(.22, .70)
    events = []
    for _, group in groupby(ordered, lambda r: datetime.fromisoformat(r["ts"])):
        batch = list(group)
        events.extend(live.batch(batch))
        investigation.batch([dict(r, device_id=("visit", r["application_id"]))
                             if r["device_id"] in shared else r for r in batch])
    # Refine existing rings only when at least two members still connect
    # through the retained evidence. Preserve single-handset-only candidates
    # when the data provide no supported partition.
    retained = defaultdict(lambda: defaultdict(int))
    for event in events:
        key = event["application_id"]
        original, clean = live.membership(key), investigation.membership(key)
        if original and clean:
            retained[original][clean] += 1
    supported = {ring: {part for part, n in parts.items() if n >= 2}
                 for ring, parts in retained.items()}
    before, after = [], []
    part_ids = {}
    for event in events:
        key = event["application_id"]
        original = dict(application_id=key, fraud_score=event["fraud_score"], ring_id=live.membership(key))
        before.append(original)
        ring = original["ring_id"]
        if supported.get(ring):
            clean = investigation.membership(key)
            ring = (part_ids.setdefault((ring, clean), f"partition_{len(part_ids)+1}")
                    if clean in supported[ring] else "")
        after.append(dict(original, ring_id=ring))
    return before, after


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    _, revised = score(read(args.input))
    write(args.output, ("application_id","fraud_score","ring_id"), revised)
