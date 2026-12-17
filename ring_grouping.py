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
    before, after = [], []
    for event in events:
        key = event["application_id"]
        original = dict(application_id=key, fraud_score=event["fraud_score"], ring_id=live.membership(key))
        before.append(original)
        after.append(dict(original, ring_id=investigation.membership(key)))
    return before, after


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    _, revised = score(read(args.input))
    write(args.output, ("application_id","fraud_score","ring_id"), revised)
