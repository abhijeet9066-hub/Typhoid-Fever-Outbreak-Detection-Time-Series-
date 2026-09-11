from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DB = PROCESSED / "typhoid_surveillance.sqlite"

TABLES = {
    "outbreak_time_series": "outbreak_time_series.csv",
    "outbreak_summary_analytics": "outbreak_summary_analytics.csv",
    "alert_periods": "alert_periods.csv",
    "data_quality_summary": "data_quality_summary.csv",
}


def main() -> None:
    for filename in TABLES.values():
        path = PROCESSED / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing {path}. Run src/02_build_surveillance.py first.")

    conn = sqlite3.connect(DB)
    try:
        counts = {}
        for table, filename in TABLES.items():
            df = pd.read_csv(PROCESSED / filename)
            df.to_sql(table, conn, if_exists="replace", index=False)
            counts[table] = len(df)

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_typhoid_study_date "
            "ON outbreak_time_series(study_id, start_date)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_typhoid_alert "
            "ON outbreak_time_series(retrospective_alert)"
        )
        conn.commit()
    finally:
        conn.close()

    print(f"SQLite database: {DB}")
    for table, count in counts.items():
        print(f"{table} rows: {count}")


if __name__ == "__main__":
    main()
