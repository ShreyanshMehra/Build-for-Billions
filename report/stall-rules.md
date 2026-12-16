# Rare-sharing rule experiment

The diagnostic replay used the original ten rare-sharing outreach populations. The 141 reviewed honest stall visits represented 140 borrowers. Of those visits, 123 had a previously unseen payout and SIM. A shared handset supplied a two-step path to someone else's payout. Within that group 84 scored 0.26 under the recent, low-traffic desk rule and 39 triggered another bridge contribution. The other 18 had previously observed payout accounts.

Candidate commit `0d3d557` changes individual scores. A handset that has served at least three payout destinations can still link applications for investigation. A two-step path through that handset alone caps the arriving application's score at 0.19 when both its SIM and payout are new. Separately, two distinct profiles retaining their respective SIMs and payouts while using the same pair of low-degree devices provide corroboration for individual review. Both versions use the deployed cutoffs of 0.22 for review and 0.70 for clustering.

Run `python stall_rules_test.py` to compare both versions on outreach seeds 204001–204010. Predictions are saved before evaluation. The benchmark checks that evidence, ring decisions, merges, and final memberships agree. It counts unique honest borrowers reviewed on stall visits, actual rings with an alert, rings alerted by the second member, competition ring recovery by overlap, and individual ring applications reviewed. The incumbent remains the default implementation. A separate check uses community-generator seeds 205001–205003.

## Fresh results

At 3% stall usage, reviewed stall borrowers fell from 122 to 26 out of 1,424. At 35%, they fell from 186 to 167 out of 15,817. No previously alerted ring lost every alert. The candidate alerted on 200 of 200 ring cases in each scenario versus 150 for the incumbent. Exact decision-time timing still matters: by the second member the rare-sharing count fell from 55 to 50. Official cluster recovery remained 50% because the graph memberships were identical.

Individual application recall on outreach rose from 41.75% to 50.95% at low sharing and from 40.45% to 50.95% at high sharing. On six fresh community-generator populations both versions alerted on all rings, but individual application recall fell from 704/1,200 to 609/1,200. The community test is an additional check on a previously studied generator, not an unseen generator.
