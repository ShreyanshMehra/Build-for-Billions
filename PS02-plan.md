# One Person, Many Phones

**Planning status.** Design finalized. Implementation and data generation await a separate go-ahead. The goal is to flag coordinated loan applications before disbursal while keeping ordinary retries and shared handsets eligible for instant approval.

## Simulation design

Generate fictional people, households, devices, SIMs and payout accounts first. Replay their applications across 60 days. Use the same field generators for every journey so formatting cannot reveal the answer.

| Population | Ring applications | Honest lookalikes | Ordinary applications |
|---|---:|---:|---:|
| Submission | 250 (5%) | 750 (15%) | 4,000 (80%) |
| Lower-sharing test | 100 (2%) | 250 (5%) | 4,650 (93%) |
| Higher-sharing test | 100 (2%) | 1,500 (30%) | 3,400 (68%) |

These counts apply to applications. The percentages are experimental choices. Target 20 submission rings across four families. Three development families cover profiles converging on one payout account, multiple profiles sharing a handset, and a group growing through overlapping entity links. Reserve the fourth family, **two groups that reconnect later**, for evaluation after the rules and thresholds are frozen.

## Six customer journeys

| Case | Comparison to simulate |
|---|---|
| Borrowed phone | One borrower retries on a friend’s or relative’s handset with their own account. In the paired case, distinct profiles converge on the same payout account. |
| SIM change | A returning borrower changes SIM and keeps the same handset and account. Compare with recurring SIM and device links across profiles. |
| Payout change | A borrower switches to a second account they own. Compare with a later, different profile using their earlier account. |
| Name variation | A retry shortens or expands a name. Also include unrelated borrowers with similar names in the same PIN code. |
| Timing | Compare one borrower retrying quickly with multiple linked profiles applying close together. |
| Two groups that reconnect later | Two groups initially appear separate. Days later, an application uses a phone from one group and a payout account from the other. Pair this with an honest borrower using a friend’s phone and their own previously seen account. Check whether the detector recognizes the first connection, weighs the earlier evidence, and preserves prior scores. The connection alone is insufficient for a fraud alert. |

## Data boundaries and entity resolution

Follow the starter kit’s eleven-column application schema. Generate synthetic Indian-shaped names, dates of birth, Tier 2–4 PIN codes, IFSC codes and ₹1,000–50,000 tickets. Keep simulated UPI aliases internal. Use synthetic opaque tokens for phones, SIMs and accounts. Exclude contacts, call logs and SMS.

Match tokens exactly within their own field. Use names and dates of birth as supporting profile evidence. The input contains neither verified account ownership nor the relationship between two borrowers. Keep journey metadata private to evaluation. The submission labels file lists only ring members and their ring IDs.

## Eight alert rules

1. Use confidence levels for retries. Count matching payout account, date of birth and full name (after spacing and capitalization cleanup) as one apparent profile for payout-reuse scoring, even when the phone changes. A matching payout account and birth date with a compatible abbreviated name indicate a possible retry. A shared device or SIM adds support. An ambiguous pair alone cannot trigger a shared-payout alert. Preserve each application as a separate record.
2. Raise risk when distinct apparent profiles use the same payout account.
3. Give handset or SIM sharing limited weight. Count a handset and SIM moving together as one observation.
4. Give greater weight to independent links across separate applications. Require corroboration before merging groups through a shared phone.
5. Use timing to strengthen existing evidence. Discount bursts attributable to retries.
6. Give an isolated change of phone, SIM or payout account little weight.
7. Carry prior evidence across days. Score each arrival using only what was observable then.
8. Score both the application and candidate cluster. Identify the shared entities, elapsed time and application that triggered review.

## Evaluation

### Ring IDs and decision history

Process applications chronologically. For identical timestamps, score each against the state immediately before that timestamp, then update the graph as a batch. Keep the application score and review decision fixed at arrival. Within each candidate group, identify the members directly supported by payout reuse across distinct profiles or corroborating links from separate events. Assign a ring ID when at least two supported members form a group and its cluster score crosses the validation threshold. Leave uncertain members unassigned. Require corroboration to merge two flagged groups.

Use a stable ID based on the earliest supported application when the ring is first flagged. On a supported merge retain the older ring ID and record the merge time. The analyst replay shows membership as known at each decision. For the competition CSV, export each original application score alongside its final supported investigation group, including earlier members linked retrospectively. Report ring recovery using final membership and time to first alert using decision-time records.

### Independent tests and calibration

Use separate development, validation and final populations with fresh synthetic entities, households, rings and random seeds. Fit rule weights on development data. On validation, choose the application threshold with the highest recall subject to at most 2% honest reviews; choose the cluster threshold that maximizes the mean of ring precision and recall. Break ties in favor of fewer alerts. Freeze generator settings, thresholds and code versions before scoring final populations. Exclude the late-connection family from development and validation. Retain its honest borrowed-phone counterpart throughout.

For the paired sharing tests, reuse the same ring applications and timestamps in both copies and vary the mix of ordinary and honest lookalike journeys. Keep the paired populations together in the final evaluation partition. Reveal final labels only after predictions are saved. Report both honest reviews per 1,000 across all legitimate applications and the rate among lookalikes. Document threshold failures and missed families.

For each numerical generator assumption record its value, unit, rationale, supporting public source where available, and a sensitivity check. Treat unsourced prevalence or timing choices as experimental settings. The baseline comparison, latency target and proposed population counts are design commitments; measured performance will come from the completed runs.

Tune on three families using development populations. Freeze rules and review thresholds, then test on fresh borrowers, rings and seeds, including the held-out family. Compare lower- and higher-sharing populations under matched conditions. Run the starter baseline on the same files and disclose that it uses final component sizes.

Report official application recall at 2% false-positive rate, ring precision and ring recall. The checker weights these 50/25/25 and matches rings at Jaccard overlap of at least 0.5. Separately report honest reviews per 1,000 legitimate applications at the frozen threshold, first alert position within each ring, and per-family results including missed rings. Benchmark a proposed p95 latency target of 50 ms per arriving application on identified hardware.

## Next steps after plan review

1. Finalize scenario definitions, token rules and the assumptions register. Cite public sources for supported facts and identify simulation choices and sensitivity ranges.
2. After implementation approval, build the seeded generator. Validate the 5,000-row applications file, labels, family declarations and schema with the starter checker.
3. Build the chronological detector behind `run.py`. Read unlabeled `applications.csv` and emit `scores.csv` with application ID, fraud score and optional ring membership.
4. Run baseline, held-out and sharing tests. Record latency and per-family misses before preparing the report.
5. Create a one-screen ring view and a 3–5 minute demo. Replay an honest shared-phone group and a flagged ring, pause at the first alert, then explain one missed case.

## Parallel execution schedule

| Stage | Owner | Work and completion condition |
|---|---|---|
| 1. Agree interfaces | Lead | After implementation approval, pin the starter schema, CLI, label isolation, decision-event fields and split manifests. Give each agent an example input and expected output shape. |
| 2A. Simulation | Generator agent | Implement reproducible development, validation and test populations, journey annotations and assumptions. Verify schema, counts and uniqueness with the checker. Keep final outcomes sealed through calibration. |
| 2B. Detection | Detector agent | Implement chronological scoring, retry confidence, candidate groups, stable IDs and merge history. Verify arrival scores on small development fixtures, including equal timestamps and benign shared handsets. |
| 2C. Evaluation | Evaluation agent | Implement the baseline comparison, split checks, threshold selection, latency measurement and per-family reporting on development fixtures. Check metrics against the official checker. |
| 2D. Analyst view | Lead | In parallel with the three agents, build a one-screen replay from example decision events. Display the exact arrival that introduced new evidence. |
| 3. Integrate and freeze | Lead with agents | Run generator to detector to report and replay on development and validation populations. Check file compatibility, tune on allowed splits, then freeze code, settings and thresholds. |
| 4. Final evaluation | Evaluation agent and lead | Save predictions before opening final labels. Run the official checker, held-out and paired sharing tests, and benchmark on named hardware. Record misses and honest reviews. |
| 5. Package and demonstrate | Lead | Assemble the required files and report, verify the documented command on a clean checkout, and record the 3–5 minute demo using measured results. |

Each agent owns its module. The lead owns shared interfaces and integration. Start Stage 2 only after Stage 1, and open the final evaluation only after the Stage 3 freeze.

## Source notes

- Use the published schema and checker as the submission contract. [Competition starter kit](https://buildforbillions.truebalance.net/starter-kit.zip)
- Ground collection and disbursal assumptions in official policy. [RBI Digital Lending Directions](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848) · [Google Play financial services policy](https://support.google.com/googleplay/android-developer/answer/9876821)
- Use reported banking fraud figures as context. Their denominator differs from digital loan applications. [RBI banking fraud tables](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23639)
- Study simulator and graph evaluation methods while generating original synthetic records. [IBM AMLSim](https://github.com/IBM/AMLSim) · [Elliptic methods paper](https://arxiv.org/abs/1908.02591)
