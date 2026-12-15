"""Chronological, label-free application scoring and supported group tracking."""
import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime

FIELDS = ("payout_account_hash", "device_id", "sim_hash")


def profile(row):
    name = row["name"].casefold().strip()
    if name.count(",") == 1:
        surname, given = name.split(",")
        if surname.strip() and given.strip():
            name = given + " " + surname
    return (" ".join(name.split()), row["dob"])


def compatible(a, b):
    def tokens(name):
        return [t[0] if len(t) == 2 and t[0].isalpha() and t[1] == "." else t
                for t in name.split()]
    x, y = tokens(a), tokens(b)
    return bool(x and y and len(x) == len(y) and all(
        u == v or (min(len(u), len(v)) == 1 and u[0] == v[0])
        for u, v in zip(x, y)))


def retry(a, b):
    p, q = profile(a), profile(b)
    if p == q:
        return 2
    if p[1] == q[1] and compatible(p[0], q[0]):
        return 1
    return 0


def stable_partial_retry(row, prior):
    name, dob = profile(row)
    old_name, old_dob = profile(prior)
    return (dob == old_dob and prior["sim_hash"] == row["sim_hash"]
            and (old_name in name.split() or name in old_name.split()))


class Detector:
    def __init__(self, threshold=0.65, cluster_threshold=0.60):
        self.index = {f: defaultdict(list) for f in FIELDS}
        self.rows = {}
        self.device_accounts = defaultdict(set)
        self.parent = {}
        self.rings = {}
        self.threshold = threshold
        self.cluster_threshold = cluster_threshold

    def root(self, k):
        while self.parent[k] != k:
            k = self.parent[k]
        return k

    def bridge_support(self, row, hits):
        """Find observed three-profile paths with a payout edge and a device/SIM edge."""
        support = {}
        for field, middle_id in hits:
            middle = self.rows[middle_id]
            if retry(row, middle):
                continue
            opposite = FIELDS[1:] if field == FIELDS[0] else FIELDS[:1]
            for other_field in opposite:
                if row[other_field] == middle[other_field]:
                    continue
                for end_id in self.index[other_field][middle[other_field]]:
                    end = self.rows[end_id]
                    if end[field] == middle[field] or retry(end, middle) or retry(end, row):
                        continue
                    support.setdefault((middle_id, end_id), (field, other_field))
        return support

    def handset_weight(self, device):
        # The first three distinct destinations receive full weight. Count only
        # destinations observed before the current timestamp batch.
        degree = len(self.device_accounts.get(device, ()))
        return 1.0 / max(1, degree - 2)

    def score(self, row):
        hits = []
        for f in FIELDS:
            for old in self.index[f][row[f]]:
                hits.append((f, old))
        payout = [old for f, old in hits if f == FIELDS[0]]
        distinct = [old for old in payout if retry(row, self.rows[old]) == 0]
        possible = [old for old in payout if retry(row, self.rows[old]) == 1]
        phone = {old for f, old in hits if f != FIELDS[0]}
        linked = set(distinct)
        # A handset/SIM observation needs support from a separate profile event.
        phone_profiles = {profile(self.rows[k]) for k in phone
                          if retry(row, self.rows[k]) == 0}
        if len(phone_profiles) >= 2 or (distinct and any(k not in distinct for k in phone)):
            linked.update(k for k in phone if retry(row, self.rows[k]) == 0)
        score = 0.10
        if distinct:
            score += 0.57
        elif possible:
            score += 0.08
        if phone:
            score += 0.05
        if distinct and any(k not in distinct for k in linked):
            score += 0.12
        if distinct:
            elapsed = min((datetime.fromisoformat(row["ts"]) -
                           datetime.fromisoformat(self.rows[k]["ts"])).total_seconds()
                          for k in distinct)
            if elapsed <= 86400:
                score += 0.10
        evidence = []
        # Most recent distinct observation per field, retaining bounded replay size.
        for f in FIELDS:
            matching = [k for field, k in hits if field == f]
            if matching:
                k = matching[-1]
                evidence.append({"field": f, "prior_application_id": k,
                                 "elapsed_seconds": int((datetime.fromisoformat(row["ts"]) -
                                      datetime.fromisoformat(self.rows[k]["ts"])).total_seconds())})
        bridges = self.bridge_support(row, hits)
        if bridges:
            # The middle application carries the handset on either side of the
            # path. An independent SIM path keeps its full contribution.
            weight = max(self.handset_weight(self.rows[middle]["device_id"])
                         if "device_id" in fields else 1.0
                         for (middle, _), fields in bridges.items())
            score += 0.25 * weight
        elif phone_profiles and not distinct and not any(retry(row, self.rows[k]) for _, k in hits):
            # Handset reuse alone is common. Scale its contribution gradually
            # by distinct payout destinations; retries add no extra destinations.
            accounts = {self.rows[k][FIELDS[0]] for k in self.index["device_id"][row["device_id"]]
                        if retry(row, self.rows[k]) == 0}
            score += 0.02 * min(8, len(accounts)) * self.handset_weight(row["device_id"])
            if any(self.rows[k]["device_id"] != row["device_id"] and
                   retry(row, self.rows[k]) == 0 for k in self.index["sim_hash"][row["sim_hash"]]):
                score += 0.16
        score = round(min(score, 0.99), 4)
        # A shortened name with the same birth date, payout and SIM is consistent
        # with a retry. Apply only to individual review, preserving the graph.
        if payout and all(retry(row, self.rows[k]) or stable_partial_retry(row, self.rows[k]) for k in payout):
            if any(self.rows[k]["sim_hash"] == row["sim_hash"] for k in payout):
                score = min(score, .18)
        if payout and phone_profiles and any(retry(row, self.rows[k]) == 2 for k in payout):
            prior_sims = {self.rows[k]["sim_hash"] for k in payout}
            if len(prior_sims) >= 2 and row["sim_hash"] not in prior_sims:
                score = max(score, .32)
        if bridges and score < .26 and not payout:
            # A desk connection is more specific when the linked payout has
            # already crossed devices and profiles, and the desk use is recent.
            now = datetime.fromisoformat(row["ts"])
            for (middle_id, end_id), fields in bridges.items():
                if fields != ("device_id", "payout_account_hash"):
                    continue
                middle, end = self.rows[middle_id], self.rows[end_id]
                age = (now - datetime.fromisoformat(middle["ts"])).total_seconds()
                if age <= 30 * 3600 and middle["device_id"] != end["device_id"]:
                    # Scale this recency evidence by current desk traffic.
                    recent_accounts = {self.rows[k]["payout_account_hash"]
                                       for k in self.index["device_id"][row["device_id"]]
                                       if (now - datetime.fromisoformat(self.rows[k]["ts"])).total_seconds() <= 86400}
                    if len(recent_accounts) <= 2:
                        score = max(score, .26)
                    break
        for middle, end in bridges:
            linked.update((middle, end))
        if bridges:
            (middle, end), (field, other_field) = next(iter(bridges.items()))
            evidence.append({"field": field, "prior_application_id": middle,
                             "elapsed_seconds": int((datetime.fromisoformat(row["ts"]) -
                                  datetime.fromisoformat(self.rows[middle]["ts"])).total_seconds()),
                             "supporting_field": other_field, "supporting_application_id": end})
        roots = sorted({self.root(k) for k in linked})
        cluster = round(min(0.99, 0.40 + 0.25 * bool(distinct) +
                            0.20 * (len(linked) >= 2) +
                            0.12 * (len(roots) >= 2)), 4) if linked else 0.0
        if bridges:
            # Three distinct profiles supported by two independent entity types.
            cluster = max(cluster, 0.40 + 0.20 + 0.12)
        return score, linked, roots, cluster, evidence

    def batch(self, batch):
        decisions = [(row, self.score(row)) for row in batch]
        events = []
        for row, (score, linked, roots, cluster, evidence) in decisions:
            key = row["application_id"]
            self.rows[key] = row
            self.parent[key] = key
            merges = []
            # Resolve roots again since earlier batch members may have joined them.
            current = {self.root(k) for k in roots}
            ring = None
            if linked and cluster >= self.cluster_threshold:
                members = current | {key}
                flagged = sorted((self.rings[r] for r in current if r in self.rings),
                                 key=lambda x: x[0])
                retained = flagged[0] if flagged else ((row["ts"], key), "R_" + key)
                # Anchor a newly flagged group to its earliest supported arrival.
                if not flagged:
                    earliest = min((self.rows[k]["ts"], k) for k in linked)
                    retained = (earliest, "R_" + earliest[1])
                ring = retained[1]
                for item in flagged[1:]:
                    merges.append({"retired_id": item[1], "retained_id": ring})
                for r in current:
                    self.rings.pop(r, None)
                root = min(members)
                for r in members:
                    self.parent[r] = root
                self.rings[root] = retained
            events.append({"application_id": key, "ts": row["ts"], "fraud_score": score,
                           "review": score >= self.threshold, "candidate_id": "C_" + min(roots) if roots else None,
                           "ring_id": ring, "cluster_score": cluster, "evidence": evidence, "merges": merges})
        for row in batch:
            self.device_accounts[row["device_id"]].add(row["payout_account_hash"])
            for f in FIELDS:
                self.index[f][row[f]].append(row["application_id"])
        return events

    def membership(self, key):
        item = self.rings.get(self.root(key))
        return item[1] if item else ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--events")
    from pathlib import Path
    parser.add_argument("--config", default=Path(__file__).with_name("thresholds.json"),
                        help="Frozen JSON threshold settings")
    args = parser.parse_args()
    with open(args.input, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: (datetime.fromisoformat(r["ts"]), r["application_id"]))
    settings = {}
    if args.config:
        with open(args.config, encoding="utf-8") as f:
            settings = json.load(f)
    detector = Detector(**settings)
    events = []
    i = 0
    while i < len(rows):
        j = i + 1
        while j < len(rows) and datetime.fromisoformat(rows[j]["ts"]) == datetime.fromisoformat(rows[i]["ts"]):
            j += 1
        events.extend(detector.batch(rows[i:j]))
        i = j
    with open(args.output, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["application_id", "fraud_score", "ring_id"])
        for event in events:
            key = event["application_id"]
            writer.writerow([key, f'{event["fraud_score"]:.4f}', detector.membership(key)])
    if args.events:
        with open(args.events, "w", encoding="utf-8") as f:
            for event in events:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
