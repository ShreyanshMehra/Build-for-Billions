import unittest

from fragment_grouping import join_fragments


class FragmentTests(unittest.TestCase):
    def test_join_requires_two_independent_crossings_and_keeps_unrelated_visitor_out(self):
        people_and_devices = [("A","x"), ("B","x"), ("A","y"), ("B","y"), ("C","x")]
        rows = [dict(application_id=str(i),name=p,dob="1970-01-01",device_id=d,
                     payout_account_hash=p,sim_hash=p) for i,(p,d) in enumerate(people_and_devices)]
        scores = [dict(application_id=str(i),ring_id=g,fraud_score=.1)
                  for i,g in enumerate(("g1","g1","g2","g2",""))]
        self.assertEqual([r["ring_id"] for r in join_fragments(rows,scores)],["g1"]*4+[""])
        rows[3]["sim_hash"] = "different"
        self.assertEqual(join_fragments(rows,scores),scores)
