# Fresh comparison after repairing overlapping rings

Freeze: c0d2928. Previous detector: 270edf7. Unchanged thresholds: 0.40 application, 0.70 cluster. Five fresh populations of 5,000 applications each. All predictions were saved before opening evaluation labels. Seeds reproduce the same generator distributions. Lower and higher reuse the same ring records and count as a single ring cohort.

| Population / seed | Model | Score | Recall at 2% FPR | Ring precision | Ring recall | Exact overlapping rings | Recovered overlapping rings | Honest reviews |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| submission / 71001 | previous | 66.89 | 76.0% | 40.5% | 75.0% | 0/5 | 0/5 | 94/4750 |
| submission / 71001 | fixed | 74.90 | 76.0% | 47.6% | 100.0% | 5/5 | 5/5 | 94/4750 |
| submission / 71001 | baseline | 82.14 | 100.0% | 28.6% | 100.0% | 5/5 | 5/5 | 20/4750 |
| submission / 71002 | previous | 56.57 | 54.8% | 41.7% | 75.0% | 0/5 | 0/5 | 96/4750 |
| submission / 71002 | fixed | 64.60 | 54.8% | 48.8% | 100.0% | 5/5 | 5/5 | 96/4750 |
| submission / 71002 | baseline | 81.94 | 100.0% | 27.8% | 100.0% | 5/5 | 5/5 | 10/4750 |
| submission / 71003 | previous | 66.37 | 76.0% | 38.5% | 75.0% | 0/5 | 0/5 | 92/4750 |
| submission / 71003 | fixed | 74.36 | 76.0% | 45.5% | 100.0% | 5/5 | 5/5 | 92/4750 |
| submission / 71003 | baseline | 81.67 | 100.0% | 26.7% | 100.0% | 5/5 | 5/5 | 26/4750 |
| lower / 72001 | previous | 66.61 | 60.0% | 71.4% | 75.0% | 0/5 | 0/5 | 28/4900 |
| lower / 72001 | fixed | 74.23 | 60.0% | 76.9% | 100.0% | 5/5 | 5/5 | 28/4900 |
| lower / 72001 | baseline | 87.82 | 100.0% | 51.3% | 100.0% | 5/5 | 5/5 | 0/4900 |
| higher / 72001 | previous | 27.30 | 5.0% | 24.2% | 75.0% | 0/5 | 0/5 | 197/4900 |
| higher / 72001 | fixed | 34.96 | 5.0% | 29.9% | 100.0% | 5/5 | 5/5 | 197/4900 |
| higher / 72001 | baseline | 29.10 | 0.0% | 16.4% | 100.0% | 5/5 | 5/5 | 42/4900 |

The baseline uses final connected components. Its separately frozen application review cutoff is 0.90. Exact membership requires Jaccard 1.0. Competition recovery requires at least 0.5. Application scores of the previous and fixed detectors matched row for row. These tests isolate fresh draws from the same simulator; independent generators remain untested.
