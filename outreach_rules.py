"""Candidate application-score changes. The production graph supplies all memberships."""
from run import Detector, retry


class OutreachDetector(Detector):
    def score(self, row):
        score, linked, roots, cluster, evidence = super().score(row)
        account = row["payout_account_hash"]
        device = row["device_id"]
        payout_hits = self.index["payout_account_hash"].get(account, ())
        sim_hits = self.index["sim_hash"].get(row["sim_hash"], ())
        if (not payout_hits and not sim_hits and len(self.device_accounts[device]) >= 3
                and any("supporting_field" in e for e in evidence)):
            # The applicant contributes only the handset. Retain the path in
            # the graph, but do not inherit a previous user's payout risk.
            score = min(score, .19)
        elif payout_hits and sim_hits and self.handset_weight(device) >= .5:
            # A repeat borrower can change devices. Stronger evidence is two
            # distinct profiles moving between the same pair of handsets, each
            # retaining their own SIM and destination on both handsets.
            other_devices = {self.rows[k]["device_id"] for k in payout_hits
                             if k in sim_hits and retry(row, self.rows[k]) == 2
                             and self.rows[k]["device_id"] != device
                             and self.handset_weight(self.rows[k]["device_id"]) >= .5}
            if other_devices:
                for k in self.index["device_id"].get(device, ()):
                    peer = self.rows[k]
                    if peer["payout_account_hash"] == account or retry(row, peer):
                        continue
                    if any(self.rows[j]["device_id"] in other_devices
                           and self.rows[j]["payout_account_hash"] == peer["payout_account_hash"]
                           and retry(peer, self.rows[j]) == 2
                           for j in self.index["sim_hash"][peer["sim_hash"]]):
                        score = max(score, .32)
                        break
        return score, linked, roots, cluster, evidence
