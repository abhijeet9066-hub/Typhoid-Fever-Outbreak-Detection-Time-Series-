from __future__ import annotations

from pathlib import Path
import json
import math
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
PROCESSED.mkdir(parents=True, exist_ok=True)

WORKBOOK = RAW / CONFIG["target_filename"]
BASELINE = int(CONFIG["baseline_periods"])
MULT = float(CONFIG["alert_sigma_multiplier"])


def norm_col(value) -> str:
    text = "" if value is None else str(value)
    text = text.replace("\n", " ").replace("\r", " ")
    return re.sub(r"\s+", " ", text).strip()


def detect_table(sheet_name: str, markers: list[str]):
    """Find a likely header row in the first 15 rows."""
    probe = pd.read_excel(WORKBOOK, sheet_name=sheet_name, header=None, nrows=15)
    marker_lower = [m.lower() for m in markers]

    for idx, row in probe.iterrows():
        values = [norm_col(v).lower() for v in row.tolist()]
        joined = " | ".join(values)
        hits = sum(1 for m in marker_lower if m in joined)
        if hits >= max(2, len(markers) - 1):
            df = pd.read_excel(WORKBOOK, sheet_name=sheet_name, header=int(idx))
            df.columns = [norm_col(c) for c in df.columns]
            return df
    return None


def find_source_tables():
    xls = pd.ExcelFile(WORKBOOK)
    time_df = None
    summary_df = None
    time_sheet = None
    summary_sheet = None

    for sheet in xls.sheet_names:
        if time_df is None:
            candidate = detect_table(
                sheet,
                ["Study ID", "Start date", "End date", "No. of Patients"],
            )
            if candidate is not None:
                cols = {c.lower(): c for c in candidate.columns}
                if "study id" in cols and any("no. of patients" in c.lower() for c in candidate.columns):
                    time_df = candidate
                    time_sheet = sheet

        if summary_df is None:
            candidate = detect_table(
                sheet,
                ["Study ID", "Outbreak start year", "Location"],
            )
            if candidate is not None:
                lower_cols = {c.lower() for c in candidate.columns}
                if "study id" in lower_cols and (
                    "outbreak start year" in lower_cols
                    or "country" in lower_cols
                    or "location" in lower_cols
                ):
                    summary_df = candidate
                    summary_sheet = sheet

    if time_df is None:
        raise RuntimeError(
            f"Could not detect time-series sheet. Workbook sheets: {xls.sheet_names}"
        )
    if summary_df is None:
        raise RuntimeError(
            f"Could not detect outbreak-summary sheet. Workbook sheets: {xls.sheet_names}"
        )

    return time_df, summary_df, time_sheet, summary_sheet


def find_col(df: pd.DataFrame, *candidates):
    mapping = {norm_col(c).lower(): c for c in df.columns}
    for candidate in candidates:
        c = candidate.lower()
        if c in mapping:
            return mapping[c]
    for candidate in candidates:
        c = candidate.lower()
        for low, original in mapping.items():
            if c in low:
                return original
    return None


def clean_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def main() -> None:
    if not WORKBOOK.exists():
        raise FileNotFoundError("Run src/01_extract_osf.py first.")

    time_raw, summary_raw, time_sheet, summary_sheet = find_source_tables()

    # Identify source columns.
    study_col = find_col(time_raw, "Study ID")
    start_col = find_col(time_raw, "Start date")
    end_col = find_col(time_raw, "End date")
    patients_col = find_col(time_raw, "No. of Patients")
    suspected_col = find_col(time_raw, "Suspected")
    confirmed_col = find_col(time_raw, "Confirmed")
    probable_col = find_col(time_raw, "Probable")

    required = {
        "Study ID": study_col,
        "Start date": start_col,
        "No. of Patients": patients_col,
    }
    missing = [name for name, col in required.items() if col is None]
    if missing:
        raise RuntimeError(f"Missing expected time-series columns: {missing}")

    ts = pd.DataFrame({
        "source_row_number": np.arange(1, len(time_raw) + 1),
        "study_id": time_raw[study_col].astype("string").str.strip(),
        "start_date": pd.to_datetime(time_raw[start_col], errors="coerce"),
        "end_date": pd.to_datetime(time_raw[end_col], errors="coerce") if end_col else pd.NaT,
        "curve_cases": clean_numeric(time_raw[patients_col]),
        "suspected": clean_numeric(time_raw[suspected_col]) if suspected_col else np.nan,
        "confirmed": clean_numeric(time_raw[confirmed_col]) if confirmed_col else np.nan,
        "probable": clean_numeric(time_raw[probable_col]) if probable_col else np.nan,
    })

    # Clean obvious empty header/footer rows.
    empty_study = ts["study_id"].isna() | (ts["study_id"].str.len() == 0)
    invalid_dates = ts["start_date"].isna()
    missing_curve = ts["curve_cases"].isna()

    valid = ts.loc[~empty_study & ~invalid_dates & ~missing_curve].copy()
    valid["study_id"] = valid["study_id"].astype(str)
    valid = valid.sort_values(
        ["study_id", "start_date", "end_date", "source_row_number"],
        kind="stable",
    ).reset_index(drop=True)

    # Normalize source summary and join selected descriptive fields.
    s_study = find_col(summary_raw, "Study ID")
    if s_study is None:
        raise RuntimeError("Summary sheet is missing Study ID.")

    keep_map = {"study_id": s_study}
    for out_name, options in {
        "location": ("Location",),
        "country": ("Country",),
        "country_iso3": ("Country 3-letter ISO", "Country 3 letter ISO"),
        "who_region": ("WHO region",),
        "outbreak_start_year": ("Outbreak start year",),
        "outbreak_end_year": ("Outbreak end year",),
        "amr_status": ("AMR status",),
        "total_confirmed_cases_source": ("Total confirmed cases",),
        "total_deaths_source": ("Total deaths",),
        "attack_rate_source": ("Attack rate (%)", "Attack rate"),
        "cfr_source": ("CFR",),
        "population_source": ("Population",),
    }.items():
        col = find_col(summary_raw, *options)
        if col is not None:
            keep_map[out_name] = col

    summary = pd.DataFrame({
        out_name: summary_raw[src_col]
        for out_name, src_col in keep_map.items()
    })
    summary["study_id"] = summary["study_id"].astype("string").str.strip()
    summary = summary.dropna(subset=["study_id"])
    summary = summary[summary["study_id"].str.len() > 0]
    summary = summary.drop_duplicates(subset=["study_id"], keep="first")

    valid = valid.merge(summary, on="study_id", how="left")

    # Time-series features.
    g = valid.groupby("study_id", group_keys=False)

    valid["previous_curve_cases"] = g["curve_cases"].shift(1)
    valid["pct_change_from_previous"] = (
        (valid["curve_cases"] - valid["previous_curve_cases"])
        / valid["previous_curve_cases"].replace(0, np.nan)
        * 100.0
    )

    # trailing baseline excludes the current observation.
    valid["baseline_mean_4"] = g["curve_cases"].transform(
        lambda s: s.shift(1).rolling(BASELINE, min_periods=BASELINE).mean()
    )
    valid["alert_threshold"] = valid["baseline_mean_4"].apply(
        lambda x: np.nan
        if pd.isna(x)
        else float(x + MULT * math.sqrt(max(float(x), 1.0)))
    )
    valid["retrospective_alert"] = (
        valid["baseline_mean_4"].notna()
        & (valid["curve_cases"] > valid["alert_threshold"])
    ).astype(int)

    valid["cumulative_curve_cases"] = g["curve_cases"].cumsum()
    first_dates = g["start_date"].transform("min")
    valid["days_from_first_period"] = (valid["start_date"] - first_dates).dt.days
    valid["interval_days_from_previous"] = g["start_date"].diff().dt.days

    # Stable display formatting for dates.
    for col in ["start_date", "end_date"]:
        valid[col] = valid[col].dt.strftime("%Y-%m-%d")

    ts_out = PROCESSED / "outbreak_time_series.csv"
    valid.to_csv(ts_out, index=False)

    alerts = valid.loc[valid["retrospective_alert"] == 1].copy()
    alerts.to_csv(PROCESSED / "alert_periods.csv", index=False)

    # Outbreak-level analytics.
    summary_rows = []
    for study_id, group in valid.groupby("study_id", sort=True):
        group = group.copy()
        group["start_date_dt"] = pd.to_datetime(group["start_date"])
        group = group.sort_values("start_date_dt", kind="stable")

        first_date = group["start_date_dt"].min()
        last_date = group["start_date_dt"].max()
        peak_idx = group["curve_cases"].idxmax()
        peak_row = group.loc[peak_idx]
        peak_date = pd.to_datetime(peak_row["start_date"])
        alert_rows = group[group["retrospective_alert"] == 1]
        first_alert = (
            pd.to_datetime(alert_rows.iloc[0]["start_date"])
            if len(alert_rows) else pd.NaT
        )

        intervals = group["start_date_dt"].diff().dt.days.dropna()
        meta = group.iloc[0]

        summary_rows.append({
            "study_id": study_id,
            "country": meta.get("country", np.nan),
            "country_iso3": meta.get("country_iso3", np.nan),
            "location": meta.get("location", np.nan),
            "who_region": meta.get("who_region", np.nan),
            "outbreak_start_year": meta.get("outbreak_start_year", np.nan),
            "outbreak_end_year": meta.get("outbreak_end_year", np.nan),
            "observation_count": int(len(group)),
            "first_observation_date": first_date.strftime("%Y-%m-%d"),
            "last_observation_date": last_date.strftime("%Y-%m-%d"),
            "observed_span_days": int((last_date - first_date).days),
            "median_interval_days": float(intervals.median()) if len(intervals) else np.nan,
            "cumulative_curve_cases": float(group["curve_cases"].sum()),
            "peak_curve_cases": float(peak_row["curve_cases"]),
            "peak_date": peak_date.strftime("%Y-%m-%d"),
            "days_to_peak": int((peak_date - first_date).days),
            "alert_periods": int(group["retrospective_alert"].sum()),
            "first_alert_date": "" if pd.isna(first_alert) else first_alert.strftime("%Y-%m-%d"),
            "days_to_first_alert": (
                np.nan if pd.isna(first_alert)
                else int((first_alert - first_date).days)
            ),
        })

    outbreak_summary = pd.DataFrame(summary_rows)
    outbreak_summary.to_csv(
        PROCESSED / "outbreak_summary_analytics.csv",
        index=False,
    )

    # Data-quality report.
    dupes = int(
        ts.loc[~empty_study & ~invalid_dates]
        .duplicated(subset=["study_id", "start_date"], keep=False)
        .sum()
    )

    quality = pd.DataFrame([
        {"metric": "source_time_series_sheet", "value": time_sheet},
        {"metric": "source_summary_sheet", "value": summary_sheet},
        {"metric": "raw_time_series_rows", "value": len(time_raw)},
        {"metric": "raw_summary_rows", "value": len(summary_raw)},
        {"metric": "rows_missing_study_id", "value": int(empty_study.sum())},
        {"metric": "rows_with_unparseable_start_date", "value": int(invalid_dates.sum())},
        {"metric": "rows_missing_no_of_patients", "value": int(missing_curve.sum())},
        {"metric": "duplicate_study_startdate_rows", "value": dupes},
        {"metric": "analytical_rows_retained", "value": len(valid)},
        {"metric": "study_ids_retained", "value": valid["study_id"].nunique()},
        {"metric": "retrospective_alert_rows", "value": int(valid["retrospective_alert"].sum())},
    ])
    quality.to_csv(PROCESSED / "data_quality_summary.csv", index=False)

    print(f"Detected time-series sheet: {time_sheet}")
    print(f"Detected summary sheet: {summary_sheet}")
    print(f"Analytical time-series rows: {len(valid):,}")
    print(f"Study IDs retained: {valid['study_id'].nunique():,}")
    print(f"Retrospective alert periods: {int(valid['retrospective_alert'].sum()):,}")
    print(f"Outbreak summary rows: {len(outbreak_summary):,}")


if __name__ == "__main__":
    main()
