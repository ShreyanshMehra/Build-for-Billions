import unittest

from outreach_rules import OutreachDetector
from run import Detector
from test_detector import row


class OutreachRulesTests(unittest.TestCase):
    def test_handset_only_cannot_inherit_payout_risk_on_shared_phone(self):
        history = [row(str(i), i, str(i), "1980-01-01", "desk", str(i), str(i)) for i in range(1,4)]
        history.append(row("4", 4, "four", "1990-01-01", "elsewhere", "4", "3"))
        arrival = row("5", 5, "five", "1991-01-01", "desk", "5", "5")
        before, after = Detector(.22,.7), OutreachDetector(.22,.7)
        for detector in (before, after):
            for entry in history:
                detector.batch([entry])
        old, new = [detector.batch([arrival])[0] for detector in (before,after)]
        self.assertTrue(old["review"])
        self.assertFalse(new["review"])
        self.assertEqual(old["evidence"], new["evidence"])
        self.assertEqual(old["ring_id"], new["ring_id"])

    def test_two_profiles_moving_across_same_pair_requires_second_profile(self):
        d = OutreachDetector(.22,.7)
        a = row("1",1,"Anju","1970-01-01","left","s1","a1")
        b = row("2",2,"Jaya","1980-01-01","left","s2","a2")
        for entry in (a,b):
            d.batch([entry])
        self.assertFalse(d.batch([dict(a,application_id="3",device_id="right",ts="2026-01-03T00:00:00")])[0]["review"])
        self.assertTrue(d.batch([dict(b,application_id="4",device_id="right",ts="2026-01-04T00:00:00")])[0]["review"])
