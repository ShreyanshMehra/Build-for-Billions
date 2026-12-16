# Frozen transfer to mobile enrollment teams

Run `python outreach_test.py` from the repository root. The benchmark verifies the detector, feature extraction, adjusted model, and thresholds against commit `2d6861b`. The fifth generator and evaluation procedure were committed before the results were scored. It uses ten fresh paired seeds, 193001–193010. In each pair, honest visits have either a 3% or a 35% chance of using a team handset. The same ring cases and honest borrowers appear in both scenarios.

Three mobile teams rotate between catchments, concentrate arrivals into appointment windows, and replace their handsets during the simulation. Some honest borrowers return with an abbreviated name or a different SIM. Rings have variable sizes and four observed patterns: beneficiary pools, returning profiles sharing equipment, linked SIM and account batches, and sparse reuse at mixed-use stalls. Each population has 5,000 applications, including 200 ring members from 20 rings and 4,800 honest visits from 4,000 borrowers. These choices are synthetic stress assumptions.

The adjusted tree and validation-matched rules use their previously frozen cutoffs. The benchmark also includes the live rules cutoff. It independently verifies the chronological rule scores and final group assignments, writes predictions for every population, then evaluates the labels. An alerted ring has at least one member above threshold. An early alert occurs by the second member. Official ring recovery uses final cluster overlap and is shared by the rankers. The unique stall-user measure counts an honest borrower once per population if any of their stall visits triggered review.
## Results at the frozen cutoffs

| Stall usage | Model | Ring application recall | Honest visits reviewed | Honest stall visits reviewed | Rings alerted | By second member |
|---|---|---:|---:|---:|---:|---:|
| 3% | Adjusted tree | 48.40% | 3.27% | 194/1,457 | 200/200 | 53/200 |
| 3% | Validation-matched rules | 41.60% | 1.15% | 155/1,457 | 150/200 | 52/200 |
| 35% | Adjusted tree | 47.25% | 2.09% | 294/16,732 | 200/200 | 50/200 |
| 35% | Validation-matched rules | 40.40% | 0.95% | 199/16,732 | 150/200 | 50/200 |

In the rare-sharing scenario the tree sent 193 of 1,452 distinct honest stall users to review on a stall visit. The matched rules sent 154 and the deployed rules sent 140. The tree exceeded the overall honest-review budget in all ten rare-sharing runs and seven of ten common-sharing runs. Both rule cutoffs stayed under budget throughout. At the checker’s 2% FPR operating point, tree versus rules application recall was 40.90% versus 46.10% for rare sharing and 43.25% versus 42.90% for common sharing. Final ring recovery was 50% for both rankers in both settings.
