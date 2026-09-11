from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone
import hashlib
import json
import sys

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

API_ROOT = CONFIG["osf_api_root"]
TARGET = CONFIG["target_filename"]


def get_json(url: str) -> dict:
    req = Request(
        url,
        headers={
            "User-Agent": "typhoid-outbreak-surveillance-portfolio/1.0",
            "Accept": "application/json",
        },
    )
    with urlopen(req, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def find_target(url: str):
    """Recursively search OSF storage for the published workbook."""
    next_url = url

    while next_url:
        payload = get_json(next_url)
        for item in payload.get("data", []):
            attrs = item.get("attributes", {})
            name = attrs.get("name", "")
            kind = attrs.get("kind", "")
            links = item.get("links", {})

            if kind == "file" and name == TARGET:
                download_url = links.get("download")
                if not download_url:
                    raise RuntimeError("OSF file found but no download URL was provided.")
                return download_url, item

            if kind == "folder":
                related = (
                    item.get("relationships", {})
                    .get("files", {})
                    .get("links", {})
                    .get("related", {})
                )
                folder_url = related.get("href") if isinstance(related, dict) else None
                if folder_url:
                    found = find_target(folder_url)
                    if found:
                        return found

        next_link = payload.get("links", {}).get("next")
        if isinstance(next_link, dict):
            next_url = next_link.get("href")
        else:
            next_url = next_link

    return None


def download_bytes(url: str) -> bytes:
    req = Request(
        url,
        headers={
            "User-Agent": "typhoid-outbreak-surveillance-portfolio/1.0",
            "Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*;q=0.8",
        },
    )
    with urlopen(req, timeout=180) as response:
        return response.read()


def main() -> None:
    print("Locating published typhoid outbreak workbook on OSF...")
    found = find_target(API_ROOT)
    if not found:
        raise RuntimeError(
            f"Could not find {TARGET!r} through the public OSF API. "
            "Check the OSF project and update config/config.json if the file has moved."
        )

    download_url, item = found
    print(f"Found: {item.get('attributes', {}).get('name')}")

    print("Downloading source workbook...")
    raw = download_bytes(download_url)
    if len(raw) < 1000:
        raise RuntimeError("Downloaded workbook is unexpectedly small.")

    out = RAW / TARGET
    out.write_bytes(raw)

    digest = hashlib.sha256(raw).hexdigest()

    wb = openpyxl.load_workbook(out, read_only=True, data_only=True)
    sheet_meta = {}
    for ws in wb.worksheets:
        sheet_meta[ws.title] = {
            "max_row": int(ws.max_row),
            "max_column": int(ws.max_column),
        }
    wb.close()

    metadata = {
        "dataset": "Time series data on typhoid fever incidence during outbreaks from 2000 to 2022",
        "osf_node": CONFIG["osf_node"],
        "source_doi": CONFIG["source_doi"],
        "article_doi": CONFIG["article_doi"],
        "target_filename": TARGET,
        "download_url": download_url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": digest,
        "downloaded_bytes": len(raw),
        "workbook_sheets": sheet_meta,
        "synthetic_data": False,
    }
    (RAW / "source_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"Downloaded bytes: {len(raw):,}")
    print(f"SHA-256: {digest}")
    print(f"Workbook sheets: {len(sheet_meta)}")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
