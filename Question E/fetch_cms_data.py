import argparse
import csv
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_BASE = "https://data.cms.gov/provider-data/api/1/datastore/query"


def fetch_json(url: str, timeout: int = 60) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "cms-fetch-script/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def detect_fields(payload: Dict[str, Any], rows: List[Any]) -> List[str]:
    schema = payload.get("schema")
    if isinstance(schema, dict):
        fields = schema.get("fields")
        if isinstance(fields, list):
            names = []
            for f in fields:
                if isinstance(f, dict):
                    name = f.get("name") or f.get("id")
                    if name:
                        names.append(str(name))
            if names:
                return names

    keys = payload.get("keys")
    if isinstance(keys, list) and keys:
        return [str(k) for k in keys]

    if rows and isinstance(rows[0], dict):
        return list(rows[0].keys())

    return []


def normalize_rows(payload: Dict[str, Any], rows: List[Any], fields: List[str]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    if not rows:
        return out

    if isinstance(rows[0], dict):
        for r in rows:
            out.append({k: r.get(k) for k in fields})
        return out

    keys = payload.get("keys")
    if isinstance(keys, list) and isinstance(rows[0], list):
        use_keys = [str(k) for k in keys]
        for r in rows:
            item = {}
            for i, k in enumerate(use_keys):
                item[k] = r[i] if i < len(r) else None
            out.append(item)
        return out

    raise RuntimeError("Unsupported row format from CMS API response.")


def parse_count(payload: Dict[str, Any]) -> Optional[int]:
    c = payload.get("count")
    if c is None:
        return None
    try:
        return int(c)
    except (TypeError, ValueError):
        return None


def build_url(base: str, dataset_id: str, index: str, offset: int, page_size: int) -> str:
    params = {
        "offset": str(offset),
        "size": str(page_size),
        "limit": str(page_size),
        "format": "json",
        "results": "true",
        "count": "true",
        "schema": "true",
        "keys": "true",
        "rowIds": "false",
    }
    qs = urllib.parse.urlencode(params)
    return f"{base.rstrip('/')}/{dataset_id}/{index}?{qs}"


def fetch_all(base: str, dataset_id: str, index: str, page_size: int, sleep_sec: float) -> Tuple[List[str], List[Dict[str, Any]]]:
    offset = 0
    fields: List[str] = []
    all_rows: List[Dict[str, Any]] = []
    expected_total: Optional[int] = None

    while True:
        url = build_url(base, dataset_id, index, offset, page_size)
        payload = fetch_json(url)

        rows = payload.get("results")
        if rows is None:
            rows = payload.get("data", [])
        if not isinstance(rows, list):
            raise RuntimeError("CMS API response does not contain a list in 'results' or 'data'.")

        if expected_total is None:
            expected_total = parse_count(payload)

        if not fields:
            fields = detect_fields(payload, rows)
            if not fields and rows:
                raise RuntimeError("Could not detect CSV field names from CMS response.")

        if not rows:
            break

        norm = normalize_rows(payload, rows, fields)
        all_rows.extend(norm)
        offset += len(rows)

        print(f"Fetched {len(all_rows)} rows...", file=sys.stderr)

        if expected_total is not None and offset >= expected_total:
            break
        if len(rows) < page_size:
            break
        if sleep_sec > 0:
            time.sleep(sleep_sec)

    return fields, all_rows


def write_csv(path: Path, fields: List[str], rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch CMS Provider Data dataset to local CSV.")
    parser.add_argument("--dataset-id", required=True, help="CMS dataset ID (e.g. 23ew-n7w9).")
    parser.add_argument("--index", default="0", help="Resource index for dataset query endpoint (default: 0).")
    parser.add_argument("--base-url", default=DEFAULT_BASE, help="CMS datastore query base URL.")
    parser.add_argument("--page-size", type=int, default=500, help="Rows per request.")
    parser.add_argument("--sleep-sec", type=float, default=0.0, help="Sleep time between page requests.")
    parser.add_argument(
        "--output",
        default="Question E/data/cms_dialysis.csv",
        help="Output CSV path.",
    )
    args = parser.parse_args()

    fields, rows = fetch_all(
        base=args.base_url,
        dataset_id=args.dataset_id,
        index=args.index,
        page_size=args.page_size,
        sleep_sec=args.sleep_sec,
    )

    if not rows:
        raise RuntimeError("No rows returned from CMS API.")

    out_path = Path(args.output).resolve()
    write_csv(out_path, fields, rows)
    print(f"Saved {len(rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
