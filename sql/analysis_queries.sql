-- Typhoid Outbreak Time-Series Surveillance

-- 1. Outbreak curve portfolio
SELECT
    study_id,
    country,
    location,
    observation_count,
    cumulative_curve_cases,
    peak_curve_cases,
    peak_date,
    days_to_peak,
    alert_periods,
    first_alert_date,
    days_to_first_alert
FROM outbreak_summary_analytics
ORDER BY cumulative_curve_cases DESC;

-- 2. Retrospective screening alerts
SELECT
    study_id,
    country,
    location,
    start_date,
    curve_cases,
    ROUND(baseline_mean_4, 2) AS baseline_mean_4,
    ROUND(alert_threshold, 2) AS alert_threshold,
    ROUND(pct_change_from_previous, 1) AS pct_change_from_previous
FROM alert_periods
ORDER BY study_id, start_date;

-- 3. Fastest observed time to peak
SELECT
    study_id,
    country,
    location,
    observation_count,
    peak_curve_cases,
    days_to_peak,
    median_interval_days
FROM outbreak_summary_analytics
WHERE days_to_peak IS NOT NULL
ORDER BY days_to_peak ASC, peak_curve_cases DESC;

-- 4. Curves with no retrospective screening alert
SELECT
    study_id,
    country,
    location,
    observation_count,
    peak_curve_cases,
    cumulative_curve_cases
FROM outbreak_summary_analytics
WHERE alert_periods = 0
ORDER BY cumulative_curve_cases DESC;

-- 5. Data-quality checks
SELECT
    metric,
    value
FROM data_quality_summary;
