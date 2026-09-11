# Data Dictionary

## `outbreak_time_series.csv`

| Field | Meaning |
|---|---|
| study_id | Source study identifier |
| start_date | Source period start date |
| end_date | Source period end date |
| curve_cases | `No. of Patients` from source time-series sheet |
| suspected | Source suspected count where present |
| confirmed | Source confirmed count where present |
| probable | Source probable count where present |
| previous_curve_cases | Previous retained period count |
| pct_change_from_previous | Percentage change from previous retained period |
| baseline_mean_4 | Mean of previous four retained counts |
| alert_threshold | Baseline mean + 3 × sqrt(max(baseline,1)) |
| retrospective_alert | 1 when current count exceeds threshold |
| cumulative_curve_cases | Running sum within Study ID |
| days_from_first_period | Calendar days since first retained start date |
| country | Joined source country when available |
| location | Joined source outbreak location when available |
| who_region | Joined WHO region when available |

## `outbreak_summary_analytics.csv`

| Field | Meaning |
|---|---|
| study_id | Source study identifier |
| observation_count | Retained time-series periods |
| cumulative_curve_cases | Sum of retained `No. of Patients` values |
| peak_curve_cases | Maximum retained count |
| peak_date | Start date of maximum retained count |
| days_to_peak | Calendar days from first retained period |
| first_alert_date | First retrospective screening alert |
| days_to_first_alert | Calendar days to first alert |
| alert_periods | Number of flagged periods |
| median_interval_days | Median difference between consecutive period start dates |

## `data_quality_summary.csv`

Contains row-level processing counts including invalid dates, missing main curve counts, duplicate Study ID/date pairs and analytical rows retained.
