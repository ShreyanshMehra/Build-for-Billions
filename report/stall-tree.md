# Shared-stall tree experiment

## Diagnosis

On market seeds 173001–173003 at 45% assisted visits, the original tree flagged 437 honest assisted applications. Of these, 430 had prior handset use but no prior SIM or payout match, and 411 scored below the deployed rule threshold. Across all honest applicants in those paired populations, 420 crossed the tree cutoff upward when stall use increased from 10% to 45%.

As a feature sensitivity check, replacing the handset recency input with its missing-value sentinel alone moved 234 of the 437 below the cutoff. Removing the one-day handset count alone moved 166 below. These interventions overlap and do not establish independent causes.

## Frozen design

The experimental tree retains the original arrival-time graph. For a handset-only match with no supporting payout path, it uses binned counts of previous handset use and omits precise handset timing and derived rule and cluster scores. Direct payout and SIM evidence remains available. Training includes fresh market-day visits alongside the three earlier simulators. Neither stall labels nor applicant identifiers enter the model.

Train with `python stall_ranker.py train`. Market seeds 180001–180005 are for training and 181001–181005 for validation. The original tree, revised tree and rules each receive a cutoff meeting the same strict 2% review constraint on every validation population. The deployed rule and original tree cutoffs are also reported as historical controls.

Run `python market_test.py --adjusted` to reproduce the fresh-seed benchmark. Seeds 182001–182010 each produce a lower- and higher-sharing population with matched ring cases. Each population has 240 ring and 4,760 honest applications. All predictions are saved before evaluation. The benchmark checks rule scores and final ring assignments against an independent replay of the production detector. This tests transfer across seeds of the market simulator after training on other populations from that simulator.
# Fresh results

| Stall share | Ranker | Ring recall at frozen cutoff | Honest reviews | Honest assisted reviews | Rings alerted by member two |
|---|---|---:|---:|---:|---:|
| 10% | Validation-matched rules | 46.83% | 0.44% | 4.38% | 35.00% |
| 10% | Original tree, recalibrated | 45.46% | 0.30% | 2.74% | 34.58% |
| 10% | Adjusted tree | 54.38% | 1.20% | 6.80% | 36.25% |
| 45% | Validation-matched rules | 46.04% | 0.19% | 0.42% | 34.17% |
| 45% | Original tree, recalibrated | 45.17% | 1.68% | 3.74% | 34.58% |
| 45% | Adjusted tree | 52.42% | 1.24% | 0.27% | 34.17% |

The adjusted tree stayed below 2% overall on all twenty populations. The highest observed honest-review rate was 1.47%. At the official recall-at-2%-FPR operating point the adjusted tree achieved 54.38% and 52.42%, compared with 48.00% and 46.04% for the rules. See [per-seed results](stall-tree.csv) for the unchanged deployed cutoffs and all controls.
