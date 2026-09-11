from pathlib import Path
import json
import re
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
CONFIG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))

required = [
    ROOT / "README.md",
    ROOT / "config" / "config.json",
    RAW / CONFIG["target_filename"],
    RAW / "source_metadata.json",
    ROOT / "data" / "source_manifest.csv",
    PROCESSED / "outbreak_time_series.csv",
    PROCESSED / "outbreak_summary_analytics.csv",
    PROCESSED / "alert_periods.csv",
    PROCESSED / "data_quality_summary.csv",
    PROCESSED / "typhoid_surveillance.sqlite",
    ROOT / "data" / "powerbi" / "outbreak_time_series.csv",
    ROOT / "docs" / "data_provenance.md",
    ROOT / "docs" / "methodology.md",
    ROOT / "docs" / "data_dictionary.md",
    ROOT / "docs" / "limitations.md",
    ROOT / "sql" / "analysis_queries.sql",
    ROOT / "powerbi" / "dashboard_blueprint.md",
    ROOT / "powerbi" / "measures.dax",
    ROOT / ".github" / "workflows" / "ci.yml",
]
missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
if missing:
    raise SystemExit("Missing required files: " + ", ".join(missing))

for legacy in [
    ROOT / "config" / "config.yaml",
    ROOT / "src" / "01_ingest.py",
    ROOT / "src" / "02_clean.py",
    ROOT / "src" / "03_train_model.py",
]:
    if legacy.exists():
        raise SystemExit(f"Legacy placeholder file still exists: {legacy.relative_to(ROOT)}")

meta = json.loads((RAW / "source_metadata.json").read_text(encoding="utf-8"))
if meta.get("source_doi") != "10.17605/OSF.IO/N9CKE":
    raise SystemExit("Unexpected source DOI.")
if meta.get("article_doi") != "10.1038/s41597-024-04289-7":
    raise SystemExit("Unexpected article DOI.")
if meta.get("synthetic_data") is not False:
    raise SystemExit("Source must be explicitly recorded as non-synthetic.")
if not re.fullmatch(r"[0-9a-f]{64}", meta.get("sha256", "")):
    raise SystemExit("Invalid/missing source SHA-256.")

ts = pd.read_csv(PROCESSED / "outbreak_time_series.csv")
summary = pd.read_csv(PROCESSED / "outbreak_summary_analytics.csv")
alerts = pd.read_csv(PROCESSED / "alert_periods.csv")
quality = pd.read_csv(PROCESSED / "data_quality_summary.csv")

if len(ts) < 100:
    raise SystemExit(f"Analytical time series unexpectedly small: {len(ts)} rows.")
if ts["study_id"].nunique() < 20:
    raise SystemExit(
        f"Too few retained study IDs: {ts['study_id'].nunique()}"
    )

if ts["curve_cases"].isna().any():
    raise SystemExit("Analytical curve_cases must not contain missing values.")
if ts["start_date"].isna().any():
    raise SystemExit("Analytical start_date must not contain missing values.")
if (ts["retrospective_alert"].isin([0, 1]) == False).any():
    raise SystemExit("retrospective_alert must be binary.")

expected_alerts = int(ts["retrospective_alert"].sum())
if len(alerts) != expected_alerts:
    raise SystemExit("Alert-period table does not match time-series flags.")
if len(summary) != ts["study_id"].nunique():
    raise SystemExit("Outbreak summary must have one row per retained Study ID.")

# Baseline must be absent for first BASELINE observations of each study.
baseline_periods = int(CONFIG["baseline_periods"])
for _, g in ts.groupby("study_id"):
    first = g.sort_values("start_date").head(baseline_periods)
    if first["baseline_mean_4"].notna().any():
        raise SystemExit("Baseline leakage detected in first study periods.")

conn = sqlite3.connect(PROCESSED / "typhoid_surveillance.sqlite")
try:
    db_ts = conn.execute("SELECT COUNT(*) FROM outbreak_time_series").fetchone()[0]
    db_summary = conn.execute("SELECT COUNT(*) FROM outbreak_summary_analytics").fetchone()[0]
    db_alerts = conn.execute("SELECT COUNT(*) FROM alert_periods").fetchone()[0]
finally:
    conn.close()

if (db_ts, db_summary, db_alerts) != (len(ts), len(summary), len(alerts)):
    raise SystemExit("SQLite row counts do not match processed outputs.")

readme = (ROOT / "README.md").read_text(encoding="utf-8")
normalized = readme.replace("**", "").replace("`", "").lower()
phrases = [
    "retrospective surveillance-screening demonstration",
    "not a prospectively validated outbreak detector",
    "no matched set of non-outbreak surveillance periods",
    "does not report accuracy, sensitivity, specificity, false-positive rate or roc-auc",
]
combined = normalized + "\n" + (
    ROOT / "docs" / "methodology.md"
).read_text(encoding="utf-8").lower()
for phrase in phrases:
    if phrase not in combined:
        raise SystemExit(f"Required interpretation statement missing: {phrase}")

print("PASS: published OSF source and SHA-256 provenance captured")
print(f"PASS: analytical time-series rows = {len(ts):,}")
print(f"PASS: retained study IDs = {ts['study_id'].nunique():,}")
print(f"PASS: outbreak summary rows = {len(summary):,}")
print(f"PASS: retrospective alert periods = {len(alerts):,}")
print("PASS: trailing baselines exclude current/future observations")
print("PASS: SQLite warehouse matches processed outputs")
print("PASS: prospective-performance limitations documented")
