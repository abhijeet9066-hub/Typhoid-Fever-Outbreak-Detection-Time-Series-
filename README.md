# Typhoid Outbreak Time-Series Surveillance

A reproducible **OSF + Scientific Data + Python + SQL + Power BI** portfolio project built from a published dataset of typhoid outbreak time series from 2000–2022.

> **Interpretation warning:** Every series in the source dataset comes from a documented typhoid outbreak. The alert logic in this repository is therefore a **retrospective surveillance-screening demonstration**, not a prospectively validated outbreak detector. The project cannot estimate false-positive rates, population incidence, or real-world alert sensitivity because it does not include non-outbreak surveillance periods.

## Why This Repository Was Rebuilt

The original repository was a generic placeholder. It mentioned WHO/HDX/public surveillance data, anomaly detection and time-series ML, but contained no real typhoid dataset and no defensible outbreak-detection workflow.

This rebuild uses a specific, citable public dataset:

**Koh et al. — “Time series data on typhoid fever incidence during outbreaks from 2000 to 2022,” Scientific Data (2025).**

The associated dataset is hosted on the Open Science Framework (OSF):

```text
Data DOI: 10.17605/OSF.IO/N9CKE
Article DOI: 10.1038/s41597-024-04289-7
```

The paper reports **39 typhoid outbreaks** drawn from 35 peer-reviewed articles, with daily, weekly, or monthly outbreak time series.

## Source Workbook

The repair script downloads:

```text
Typhoid_Outbreak_Time_Series_2000_2022.xlsx
```

from the public OSF project and stores:

```text
data/raw/source_metadata.json
```

containing:

- retrieval timestamp;
- OSF file URL;
- SHA-256 checksum;
- file size;
- workbook sheet names;
- detected source-table dimensions.

The original workbook is retained in `data/raw/` so GitHub Actions can rebuild the project without querying OSF.

## Source Tables Used

The published workbook contains an outbreak summary sheet and a time-series sheet.

The project preserves and normalizes:

- `Study ID`
- outbreak location/country metadata where available
- start date
- end date
- `No. of Patients`
- suspected cases
- confirmed cases
- probable cases
- outbreak-level summary fields

The paper defines `No. of Patients` as the total number of patients represented in the extracted epidemic curve, including suspected, confirmed and probable cases.

## Surveillance-Screening Logic

For each Study ID, time periods are ordered chronologically.

The primary count used for the screening demonstration is:

```text
curve_cases = No. of Patients
```

No synthetic counts are created.

For each observation with at least four prior valid observations, the project calculates a trailing baseline from the **previous four periods only**:

```text
baseline_mean = mean(previous 4 curve counts)

alert_threshold =
baseline_mean
+ 3 × sqrt(max(baseline_mean, 1))
```

The current observation is flagged when:

```text
curve_cases > alert_threshold
```

Additional fields include:

- previous-period case count;
- percentage change;
- four-period trailing mean;
- alert threshold;
- retrospective alert flag;
- cumulative cases;
- elapsed days from first observed period.

This is a simple explainable count-screening rule for portfolio analytics. It is **not presented as a validated epidemiological alarm algorithm**.

## Why We Do Not Report ROC-AUC or “Prediction Accuracy”

The source dataset consists of already-identified outbreaks.

There is no matched set of non-outbreak surveillance periods and therefore no valid negative class for measuring:

- specificity;
- false-positive rate;
- ROC-AUC;
- prospective detection accuracy.

Reporting those metrics would create unsupported performance claims.

Instead, the project reports descriptive quantities such as:

- time to first retrospective alert;
- number of alert periods;
- peak curve count;
- time to peak;
- cumulative curve counts;
- curve duration;
- reporting interval distribution.

## Analytical Outputs

### `outbreak_time_series.csv`

Cleaned chronological source observations with surveillance features.

### `outbreak_summary_analytics.csv`

One row per Study ID with:

- country/location metadata when available;
- source observation count;
- first/last observed date;
- duration;
- peak cases;
- peak date;
- cumulative curve cases;
- first retrospective alert date;
- days to first retrospective alert;
- number of retrospective alerts.

### `alert_periods.csv`

Only periods flagged by the retrospective screening rule.

### `data_quality_summary.csv`

Documents source row counts, missing dates, missing main curve counts, duplicate study-date rows and retained analytical rows.

## Pipeline

```text
OSF public research dataset
        ↓
src/01_extract_osf.py
        ↓
data/raw/Typhoid_Outbreak_Time_Series_2000_2022.xlsx
        ↓
src/02_build_surveillance.py
        ↓
data/processed/
        ↓
src/03_build_sqlite.py
        ↓
data/processed/typhoid_surveillance.sqlite
        ↓
src/04_export_powerbi.py
        ↓
data/powerbi/
```

## Run

```bash
python -m pip install -r requirements.txt
python src/01_extract_osf.py
python src/02_build_surveillance.py
python src/03_build_sqlite.py
python src/04_export_powerbi.py
python src/validate_repo.py
```

GitHub Actions does not call the live OSF service. CI rebuilds all derived outputs from the committed source workbook.

## Power BI

Recommended pages:

1. Outbreak Portfolio Overview
2. Epidemic Curves by Study
3. Retrospective Surveillance Alerts
4. Peak & Duration Comparison
5. Geography & Reporting Frequency
6. Data Quality & Methodology

## Interview Summary

> I rebuilt a placeholder typhoid project using a published OSF dataset containing time series from documented culture-confirmed typhoid outbreaks between 2000 and 2022. I programmatically retrieve the source workbook, preserve source provenance with SHA-256 hashing, normalize outbreak and time-series tables, create explainable trailing-baseline screening alerts without using future data, summarize time-to-peak and time-to-alert metrics, load the outputs into SQLite, and export Power BI-ready tables. I explicitly avoid claiming ROC-AUC or prospective outbreak-detection accuracy because the dataset contains outbreak series but no non-outbreak control periods.

## Skills Demonstrated

- infectious-disease surveillance analytics
- published-research data integration
- OSF API ingestion
- time-series engineering
- leakage-aware trailing baselines
- explainable anomaly screening
- pandas / NumPy
- Excel ingestion
- SQLite / SQL
- Power BI modeling
- SHA-256 data provenance
- GitHub Actions CI
- responsible healthcare-data interpretation

## Author

**Abhijeet Vasantrao Patil**  
GitHub: https://github.com/abhijeet9066-hub
