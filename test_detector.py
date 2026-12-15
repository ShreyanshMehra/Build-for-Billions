import unittest
from run import Detector


def row(key, day, name, dob, device, sim, payout):
    return dict(application_id=key, ts=f"2026-01-{day:02d}T00:00:00",
                name=name, dob=dob, device_id=device, sim_hash=sim,
                payout_account_hash=payout)


class DetectorTests(unittest.TestCase):
    def test_partial_name_requires_matching_payout_sim_and_birth_date(self):
        detector = Detector(.22, .7)
        first = row("1", 1, "Anju Roy", "1984-03-03", "home", "sim", "payout")
        detector.batch([first])
        retry = dict(first, application_id="2", name="Anju", device_id="desk")
        self.assertLess(detector.score(retry)[0], .22)
        self.assertGreaterEqual(detector.score(dict(retry, sim_hash="new"))[0], .22)

    def test_busy_device_bridge_remains_visible_below_review_threshold(self):
        d = Detector(.25, .7)
        for i in range(1, 7):
            d.batch([row(str(i), i, str(i), "1970-01-01", "desk", str(i), str(i))])
        d.batch([row("7", 7, "Seven", "1971-01-01", "other", "7", "1")])
        event = d.batch([row("8", 8, "Eight", "1972-01-01", "desk", "8", "8")])[0]
        self.assertFalse(event["review"])
        self.assertTrue(event["ring_id"])
        self.assertTrue(any("supporting_field" in link for link in event["evidence"]))

    def test_family_handset_and_surname_first_retry(self):
        d = Detector(.25, .70)
        for i, name in enumerate(("Anu Das", "Bina Das", "Chitra Das"), 1):
            item = row(str(i), i, name, f"198{i}-01-01", "home", str(i), str(i))
            self.assertFalse(d.batch([item])[0]["review"])
        later = dict(item, application_id="4", name="Das, Chitra", ts="2026-01-04T10:00:00")
        self.assertFalse(d.batch([later])[0]["review"])
        unrelated = dict(later, application_id="5", dob="1970-03-03", ts="2026-01-05T10:00:00")
        self.assertTrue(d.batch([unrelated])[0]["review"])

    def test_dotted_initial_is_a_possible_retry(self):
        detector = Detector(threshold=.4, cluster_threshold=.7)
        first = row("1", 1, "Priya Rao", "1980-01-01", "a", "s", "p")
        detector.batch([first])
        second = row("2", 2, "P. Rao", "1980-01-01", "b", "s", "p")
        self.assertLess(detector.score(second)[0], detector.threshold)
        second["dob"] = "1981-01-01"
        self.assertGreater(detector.score(second)[0], detector.threshold)

    def test_alternating_links_promote_prior_members_only_with_corroboration(self):
        detector = Detector(threshold=.4, cluster_threshold=.7)
        chain = [row(str(i), i, str(i), "1980-01-01", device, str(i), payout)
                 for i, (device, payout) in enumerate(
                     [("x", "a"), ("x", "b"), ("y", "b"), ("y", "c")], 1)]
        decisions = [detector.batch([r])[0] for r in chain]
        self.assertEqual([e["ring_id"] for e in decisions], [None, None, "R_1", "R_1"])
        self.assertEqual({detector.membership(str(i)) for i in range(1, 5)}, {"R_1"})

    def test_batch_and_replay(self):
        detector = Detector()
        a = row("A", 1, "Alice Das", "1980-01-01", "d", "s", "p")
        b = row("B", 1, "Bina Rao", "1981-01-01", "e", "t", "p")
        first = detector.batch([a, b])
        self.assertEqual([e["fraud_score"] for e in first], [.1, .1])
        self.assertEqual(detector.membership("A"), "")
        c = row("C", 2, "Chitra Rao", "1982-01-01", "f", "u", "p")
        event = detector.batch([c])[0]
        self.assertTrue(event["review"])
        self.assertEqual(event["ring_id"], "R_A")
        self.assertEqual(detector.membership("A"), "R_A")
        self.assertIsNone(first[0]["ring_id"])
        self.assertEqual(event["evidence"][0]["elapsed_seconds"], 86400)

    def test_shared_handset_and_retry(self):
        detector = Detector()
        a = row("A", 1, "Alice Das", "1980-01-01", "d", "s", "p")
        b = row("B", 2, "Bina Rao", "1981-01-01", "d", "s", "q")
        c = row("C", 3, "Alice Das", "1980-01-01", "x", "y", "p")
        detector.batch([a])
        event = detector.batch([b])[0]
        self.assertFalse(event["review"])
        self.assertIsNone(event["ring_id"])
        event = detector.batch([c])[0]
        self.assertFalse(event["review"])
        self.assertIsNone(event["ring_id"])


if __name__ == "__main__":
    unittest.main()
