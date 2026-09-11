# Power BI Dashboard Blueprint

## Page 1 — Outbreak Portfolio Overview

Cards:
- retained outbreak series
- total retained curve cases
- retrospective alert periods
- median/average time to peak

Visuals:
- outbreak series by country
- peak curve cases by Study ID

Mandatory note:

> The source consists of known outbreaks. Screening alerts are retrospective analytical flags, not validated prospective outbreak alarms.

## Page 2 — Epidemic Curves

Line chart:
- X: start_date
- Y: curve_cases
- small multiple / slicer: study_id

Overlay:
- baseline_mean_4
- alert_threshold

## Page 3 — Retrospective Alerts

Table:
- Study ID
- date
- curve cases
- baseline
- threshold
- percent change
- alert flag

## Page 4 — Peak & Duration Comparison

Scatter:
- days_to_peak
- peak_curve_cases
- bubble: cumulative_curve_cases

Table:
- observation_count
- observed_span_days
- median_interval_days

## Page 5 — Geography

Use country/location fields supplied by source workbook.

Do not infer missing geography.

## Page 6 — Data Quality & Methodology

Show:
- source DOI
- article DOI
- OSF retrieval hash
- sheet detection results
- missing-date count
- missing No. of Patients count
- alert formula
- absence of non-outbreak controls
- no ROC-AUC / accuracy claim
