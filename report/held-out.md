# Frozen detector versus starter baseline

Freeze commit `87f2b0d`. Application threshold 0.40, cluster threshold 0.70. The baseline review cutoff of 0.9 was independently selected on validation under the same 2% honest-review budget. All prediction files were written before evaluating final labels. Baseline scores use the completed graph, including future applications.

| Population | Model | Recall at 2% FPR | Ring precision | Ring recall | Points / 100 | Honest reviews | Borrowed-phone reviews |
|---|---|---:|---:|---:|---:|---:|---:|
| validation | Detector | 71.5% | 40.0% | 70.0% | 63.25 | 95/4800 | 16/150 |
| validation | Baseline | 100.0% | 29.0% | 100.0% | 82.25 | 26/4800 | 22/150 |
| submission | Detector | 76.0% | 42.9% | 75.0% | 67.46 | 95/4750 | 18/150 |
| submission | Baseline | 100.0% | 27.8% | 100.0% | 81.94 | 12/4750 | 10/150 |
| lower | Detector | 60.0% | 71.4% | 75.0% | 66.61 | 31/4900 | 4/50 |
| lower | Baseline | 100.0% | 54.1% | 100.0% | 88.51 | 12/4900 | 10/50 |
| higher | Detector | 5.0% | 26.3% | 75.0% | 27.83 | 188/4900 | 28/300 |
| higher | Baseline | 0.0% | 15.4% | 100.0% | 28.85 | 22/4900 | 18/300 |

## Family breakdown

Applications reviewed use frozen thresholds. Official ring recovery requires Jaccard overlap of at least 0.5. Exact recovery requires identical membership. First alerts are positions within each ring in chronological order.

| Population | Family | Model | Applications reviewed | Rings recovered | Exact rings | First alerts |
|---|---|---|---:|---:|---:|---|
| submission | late_connection | Detector | 52/62 | 5/5 | 5/5 | 2, 2, 2, 2, 2 |
| submission | overlapping_links | Detector | 27/62 | 0/5 | 0/5 | 3, 3, 3, 3, 3 |
| submission | payout_convergence | Detector | 58/63 | 5/5 | 5/5 | 2, 2, 2, 2, 2 |
| submission | shared_handset | Detector | 53/63 | 5/5 | 3/5 | 3, 3, 3, 3, 3 |
| submission | late_connection | Baseline | 62/62 | 5/5 | 5/5 | offline |
| submission | overlapping_links | Baseline | 62/62 | 5/5 | 5/5 | offline |
| submission | payout_convergence | Baseline | 63/63 | 5/5 | 5/5 | offline |
| submission | shared_handset | Baseline | 63/63 | 5/5 | 5/5 | offline |
| lower | late_connection | Detector | 15/25 | 5/5 | 0/5 | 2, 2, 2, 2, 2 |
| lower | late_connection | Baseline | 0/25 | 5/5 | 5/5 | offline |
| higher | late_connection | Detector | 15/25 | 5/5 | 0/5 | 2, 2, 2, 2, 2 |
| higher | late_connection | Baseline | 0/25 | 5/5 | 5/5 | offline |
