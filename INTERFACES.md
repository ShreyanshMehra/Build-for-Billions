# PS-02 interfaces

## Files and splits

Each population has applications.csv and evaluator-only labels.csv and journeys.csv. The latter maps application_id to journey, family and latent profile for diagnostics. Detector receives only applications.csv. labels.csv has application_id,ring_id, one row per ring member only. Never use labels or journey metadata in scoring.

Each split manifest records split, seed, generator_version, settings, file hashes, row counts, ring counts, allowed families and paired_population_id (null unless paired). Development and validation use independent entities and seeds and exclude late-connection rings. Final populations use fresh entities and seeds. Paired lower/higher sharing tests share identical ring applications and timestamps, with independent honest mixes. Seal final labels until predictions are saved. Submission has 5,000 applications, 250 ring members, 750 honest lookalikes and 4,000 ordinary applications. Target 20 rings across four families. Lower and higher sharing tests each have 5,000 rows with 100 ring members, respectively 250 and 1,500 lookalikes.

## Input and output

UTF-8 CSV with header, exactly this input order:

application_id,ts,name,dob,pin_code,device_id,sim_hash,payout_account_hash,ifsc,amount,channel
A00001,2026-10-01T17:50:00,Rupali Das,1974-11-15,781039,d_a2db2c2268f9b9a3,6ef161779f0fd862,3aa9ac4c580dd89d,IDIB0283478,1000,android

IDs unique, 1–40 alphanumeric, underscore or hyphen. ISO timestamps within 90 days, ISO dates, six-digit PIN starting 1–9, nonempty opaque tokens, IFSC four letters then 0 then six alphanumerics, amount 1000–50000, channel android/ios/web. Match tokens only within their field.

CLI: python run.py --input applications.csv --output scores.csv

Output one row per input ID, deterministic, score in [0,1], blank ring_id for unassigned:

application_id,fraud_score,ring_id
A00001,0.1200,

Export arrival score and final supported ring membership. This example illustrates shape only. Keep models and thresholds fixed during scoring.

## Replay

Process timestamp batches against the pre-batch state. Update state after all decisions in the batch. Persist immutable decision events as JSONL for analyst use, separate from submission CSV. Each event includes application_id, ts, fraud_score, review, candidate_id, ring_id, cluster_score, evidence (field, prior_application_id, elapsed_seconds), and merges (retired_id, retained_id). Null IDs indicate unassigned. Emit evidence and membership as known at decision time. Later events may merge groups using the older ID without rewriting earlier decisions. Final export resolves supported membership retrospectively.

Example event

{"application_id":"A00002","ts":"2026-10-01T18:50:00","fraud_score":0.62,"review":false,"candidate_id":"C1","ring_id":null,"cluster_score":0.4,"evidence":[{"field":"payout_account_hash","prior_application_id":"A00001","elapsed_seconds":3600}],"merges":[]}

An arrival may introduce a link without triggering review or assignment. No future component size, future membership or private label is available to the arrival scorer.

## Checker

Use python bfb_checker.py --problem PS-02 --repo . --run from the starter kit checker location, adjusting paths as needed. testcases/ holds applications.csv, labels.csv and README.md with one Attack family: line per family. Checker requires 5,000 rows, 2–10% labelled members, at least three rings and two declared families. Official metrics are recall at 2% FPR and ring precision and recall with Jaccard >= 0.5, weighted 50/25/25. Frozen operational review rates and alert timing are separate reports.
