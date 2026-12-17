"""Retrospective device-pair joins corroborated by two shared payout destinations."""
import argparse
from collections import defaultdict
from itertools import combinations

from evaluation import read
from ring_grouping import score
from run import retry
from transfer_test import write


def join(rows, scores):
    by_device = defaultdict(lambda: defaultdict(list))
    by_account = defaultdict(set)
    groups = defaultdict(set)
    labels = {r["application_id"]: r["ring_id"] for r in scores}
    for r in rows:
        device, account = r["device_id"], r["payout_account_hash"]
        by_device[device][account].append(r)
        by_account[account].add(device)
        k = r["application_id"]
        if labels[k]:
            groups[labels[k]].add(k)

    evidence = defaultdict(set)
    for account, devices in by_account.items():
        eligible = sorted(d for d in devices if len(by_device[d]) <= 6)
        for left, right in combinations(eligible, 2):
            if any(a["dob"] != b["dob"] and not retry(a,b)
                   for a in by_device[left][account] for b in by_device[right][account]):
                evidence[left,right].add(account)
    proposals = []
    for devices, accounts in evidence.items():
        if len(accounts) < 2:
            continue
        members = {r["application_id"] for d in devices for a in accounts for r in by_device[d][a]}
        touched = {labels[k] for k in members if labels[k]}
        if touched and all(groups[g] <= members for g in touched):
            proposals.append((members,min(touched)))
    seen, ambiguous = set(), set()
    for members,_ in proposals:
        ambiguous.update(members & seen)
        seen.update(members)
    for members,g in proposals:
        if not members & ambiguous:
            labels.update(dict.fromkeys(members,g))
    return [dict(r,ring_id=labels[r["application_id"]]) for r in scores]


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    rows=read(args.input)
    _,base=score(rows)
    write(args.output,base[0].keys(),join(rows,base))
