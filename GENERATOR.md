# Synthetic populations

Run `python generate.py --split development` or select validation, submission,
lower or higher. Use `--output PATH` to choose a destination. Python standard
library only. Each directory contains applications, evaluator-only labels and
journeys, and a manifest with SHA-256 hashes. Keep evaluator files away from
the detector. Generate lower and higher only after freezing the detector and
save predictions before inspecting their labels.

The paired populations use seed 4801 for identical ring records and timestamps.
Their independent honest stream changes the mix of legitimate applications.
Development and validation use separate seeds and exclude late connections.
Submission has 20 rings across four families. All values are fictional.

## Assumptions register

| Setting | Value and unit | Rationale and source | Sensitivity check |
|---|---|---|---|
| Observation period | 60 days | Plan design | Try 30 and 90 days |
| Population | 5,000 applications | [Starter kit](https://buildforbillions.truebalance.net/starter-kit.zip) contract | Check larger replay for latency |
| Submission mix | 250 ring, 750 lookalike, 4,000 ordinary applications | Experimental plan | Paired sharing tests |
| Development and validation mix | 200 ring, 750 lookalike, 4,050 ordinary applications | Independent experimental calibration | Compare split metrics |
| Paired mix | 100 ring each, 250 or 1,500 lookalikes | Experimental sharing stress | Compare paired outcomes |
| Rings | 20 per population | Plan design | Vary ring sizes and family mix |
| Link spacing | 120 seconds | Experimental burst timing | Vary spacing and compare recall |
| Late connection | 5 days | Experimental delayed evidence | Vary delay across days |
| Retry interval | 20–899 seconds | Experimental timing | Widen interval and compare honest reviews |
| Tickets | ₹1,000–50,000 in ₹1,000 steps | Starter kit bounds, uniform steps experimental | Skew toward smaller tickets |
| Dates of birth | 0–12,999 days from 1965-01-01 | Fictional adult age range | Broaden age range |
| PINs | 8 illustrative six-digit codes | Synthetic geographic concentration, no population weighting | Expand PIN pool |
| Tokens | 16 hex digits, device prefix | Synthetic opaque identifiers | Change token length |
| Channels | 3 equally sampled | Starter kit allowed values, uniform mix experimental | Change channel weights |
| IFSC | 3 format-valid examples | Starter kit format, illustrative distribution | Expand code pool |

No prevalence or timing parameter estimates real fraud rates. Public policy
context is available from the [RBI](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848)
and [Google Play](https://support.google.com/googleplay/android-developer/answer/9876821).
Sensitivity checks listed here describe proposed experiments unless separately
reported in evaluation results.

