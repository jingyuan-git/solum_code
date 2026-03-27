import csv
import datetime as dt
import io
import os
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
CMS_FETCHED_CSV = BASE_DIR / "data" / "cms_dialysis.csv"
DEFAULT_CSV = BASE_DIR / "data" / "mock_cms_dialysis.csv"
CACHE_TTL_SECONDS = 60
_CACHE: Dict[tuple, tuple[float, Any]] = {}


def normalize(value: Optional[str]) -> str:
    return (value or "").strip()


def _cache_get_or_set(key: tuple, builder):
    now = time.time()
    hit = _CACHE.get(key)
    if hit is not None:
        ts, value = hit
        if now - ts <= CACHE_TTL_SECONDS:
            return value
    value = builder()
    _CACHE[key] = (now, value)
    if len(_CACHE) > 2000:
        # Drop oldest half when cache grows too large.
        items = sorted(_CACHE.items(), key=lambda kv: kv[1][0])
        for k, _ in items[:1000]:
            _CACHE.pop(k, None)
    return value


def parse_float(value: str) -> Optional[float]:
    v = normalize(value)
    if not v:
        return None
    v = v.replace(",", "")
    v = v.replace("%", "")
    if v.lower() in {"na", "n/a", "null", "none", "not available", "suppressed"}:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def parse_year_month(row: Dict[str, str]) -> tuple[Optional[int], Optional[int]]:
    year_keys = ["Year", "year", "PY", "Report Year"]
    month_keys = ["Month", "month", "Report Month"]

    for k in year_keys:
        if k in row:
            y = parse_float(row.get(k, ""))
            if y:
                year = int(y)
                m = None
                for mk in month_keys:
                    if mk in row:
                        mv = parse_float(row.get(mk, ""))
                        if mv:
                            m = int(mv)
                            break
                return year, m

    date_candidates = [
        # CMS dialysis dataset fields (prefer mortality-related date first)
        "smr_date",
        "claims_date",
        "eqrs_date",
        "five_star_date",
        "certification_date",
        "Date",
        "Report Date",
        "As of Date",
        "Month-Year",
        "month_year",
        "Measure Period",
    ]
    for k in date_candidates:
        raw = normalize(row.get(k, ""))
        if not raw:
            continue

        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d", "%Y-%m", "%m/%Y", "%b %Y", "%B %Y"):
            try:
                d = dt.datetime.strptime(raw, fmt)
                return d.year, d.month
            except ValueError:
                pass

        m = re.search(r"(20\d{2})", raw)
        if m:
            year = int(m.group(1))
            month_match = re.search(r"(?:^|\D)(1[0-2]|0?[1-9])(?:\D|$)", raw)
            month = int(month_match.group(1)) if month_match else None
            return year, month

    return None, None


def first_existing(row: Dict[str, str], keys: List[str]) -> str:
    for k in keys:
        if k in row and normalize(row[k]):
            return normalize(row[k])
    return ""


def detect_mortality_column(fieldnames: List[str]) -> Optional[str]:
    lowered = {f.lower(): f for f in fieldnames}
    candidates = [
        "Mortality Rate (Facility)",
        "mortality rate (facility)",
        "mortality_rate_facility",
        "Mortality Rate",
    ]
    for c in candidates:
        if c.lower() in lowered:
            return lowered[c.lower()]

    for f in fieldnames:
        lf = f.lower()
        if "mortality" in lf and "rate" in lf:
            return f
    return None


def load_records(csv_path: Path) -> List[Dict[str, Any]]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        mortality_col = detect_mortality_column(fieldnames)
        if not mortality_col:
            raise RuntimeError("Could not detect mortality column in CSV.")

        out: List[Dict[str, Any]] = []
        for row in reader:
            mortality = parse_float(row.get(mortality_col, ""))
            if mortality is None:
                continue

            year, month = parse_year_month(row)
            state = first_existing(row, ["State", "Provider State", "state"])
            zip_code = first_existing(
                row,
                ["zip_code", "ZIP Code", "Facility ZIP Code", "Provider Zip Code", "ZIP", "Zip"],
            )
            facility = first_existing(
                row,
                ["Facility Name", "Provider Name", "Dialysis Facility Name", "Name", "facility_name"],
            )

            out.append(
                {
                    "year": year,
                    "month": month,
                    "state": state,
                    "zipCode": zip_code,
                    "facilityName": facility,
                    "mortality": mortality,
                }
            )

    if not out:
        raise RuntimeError("No valid mortality rows found after cleaning.")
    return out


def filter_records(
    records: List[Dict[str, Any]],
    year: Optional[int],
    month: Optional[int],
    state: Optional[str],
    zip_code: Optional[str],
    facility: Optional[str],
) -> List[Dict[str, Any]]:
    st = normalize(state).upper()
    zf = normalize(zip_code)
    ff = normalize(facility).lower()

    out = []
    for r in records:
        if year is not None and r["year"] != year:
            continue
        if month is not None and r["month"] != month:
            continue
        if st and r["state"].upper() != st:
            continue
        if zf and zf not in r["zipCode"]:
            continue
        if ff and ff not in r["facilityName"].lower():
            continue
        out.append(r)
    return out


def safe_avg(vals: List[float]) -> Optional[float]:
    if not vals:
        return None
    return sum(vals) / len(vals)


def parse_state_list(raw: Optional[str]) -> List[str]:
    if not raw:
        return []
    parts = [x.strip().upper() for x in raw.split(",")]
    return [p for p in parts if p]


def summarize(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not records:
        return {
            "total": 0,
            "avgMortality": None,
            "minMortality": None,
            "maxMortality": None,
            "top10Highest": [],
            "top10Lowest": [],
        }

    vals = [r["mortality"] for r in records]
    ordered_desc = sorted(records, key=lambda x: x["mortality"], reverse=True)
    ordered_asc = sorted(records, key=lambda x: x["mortality"])

    def brief(x: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "facilityName": x["facilityName"],
            "state": x["state"],
            "zipCode": x["zipCode"],
            "year": x["year"],
            "month": x["month"],
            "mortality": round(x["mortality"], 4),
        }

    return {
        "total": len(records),
        "avgMortality": round(sum(vals) / len(vals), 4),
        "minMortality": round(min(vals), 4),
        "maxMortality": round(max(vals), 4),
        "top10Highest": [brief(x) for x in ordered_desc[:10]],
        "top10Lowest": [brief(x) for x in ordered_asc[:10]],
    }


def build_analysis(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    monthly = defaultdict(list)
    by_state = defaultdict(list)
    by_zip = defaultdict(list)

    for r in records:
        if r["year"] is not None and r["month"] is not None:
            monthly[(r["year"], r["month"])].append(r["mortality"])
        if r["state"]:
            by_state[r["state"]].append(r["mortality"])
        if r["zipCode"]:
            by_zip[r["zipCode"]].append(r["mortality"])

    monthly_trend = [
        {
            "year": y,
            "month": m,
            "avgMortality": round(sum(v) / len(v), 4),
            "count": len(v),
        }
        for (y, m), v in sorted(monthly.items())
    ]

    state_rows = [
        {"state": s, "avgMortality": round(sum(v) / len(v), 4), "count": len(v)}
        for s, v in by_state.items()
    ]
    state_rows.sort(key=lambda x: x["avgMortality"], reverse=True)

    zip_rows = [
        {"zipCode": z, "avgMortality": round(sum(v) / len(v), 4), "count": len(v)}
        for z, v in by_zip.items()
    ]
    zip_rows.sort(key=lambda x: x["avgMortality"], reverse=True)

    dist = []
    if records:
        vals = [r["mortality"] for r in records]
        max_v = max(vals)

        # Keep familiar lower buckets, then split tail (>=18) into 2-point bins.
        edges = [0, 10, 12, 14, 16, 18]
        hi = 20
        while hi <= max_v + 2:
            edges.append(hi)
            hi += 2

        for i in range(len(edges) - 1):
            lo = edges[i]
            up = edges[i + 1]
            if i == len(edges) - 2:
                cnt = sum(1 for v in vals if lo <= v <= up)
                label = f"{lo}-{up}"
            else:
                cnt = sum(1 for v in vals if lo <= v < up)
                label = f"{lo}-{up}"
            dist.append({"bucket": label, "count": cnt})

    return {
        "monthlyTrend": monthly_trend,
        "byState": state_rows,
        "byZip": zip_rows[:100],
        "distribution": dist,
    }


def build_state_vs_national(records_no_state_filter: List[Dict[str, Any]], selected_state: Optional[str]) -> Dict[str, Any]:
    vals = [r["mortality"] for r in records_no_state_filter]
    national_avg = safe_avg(vals)
    by_state = defaultdict(list)
    for r in records_no_state_filter:
        if r["state"]:
            by_state[r["state"]].append(r["mortality"])

    rows = []
    for st, arr in by_state.items():
        st_avg = safe_avg(arr)
        if st_avg is None or national_avg is None:
            continue
        rows.append(
            {
                "state": st,
                "stateAvg": round(st_avg, 4),
                "nationalAvg": round(national_avg, 4),
                "deltaFromNational": round(st_avg - national_avg, 4),
                "count": len(arr),
            }
        )

    rows.sort(key=lambda x: abs(x["deltaFromNational"]), reverse=True)

    selected = None
    st_norm = normalize(selected_state).upper()
    if st_norm:
        for r in rows:
            if r["state"].upper() == st_norm:
                selected = r
                break

    return {
        "nationalAvg": round(national_avg, 4) if national_avg is not None else None,
        "selectedStateComparison": selected,
        "stateComparison": rows[:20],
    }


def build_side_by_side(records_no_state_filter: List[Dict[str, Any]], states: List[str]) -> List[Dict[str, Any]]:
    by_state = defaultdict(list)
    for r in records_no_state_filter:
        st = (r.get("state") or "").upper()
        if st:
            by_state[st].append(r["mortality"])

    out = []
    for st in states:
        vals = by_state.get(st, [])
        out.append(
            {
                "state": st,
                "avgMortality": round(sum(vals) / len(vals), 4) if vals else None,
                "count": len(vals),
            }
        )
    return out


def build_compare_monthly(records_no_state_filter: List[Dict[str, Any]], states: List[str]) -> List[Dict[str, Any]]:
    if not states:
        return []

    monthly_state = defaultdict(list)
    months = set()

    for r in records_no_state_filter:
        st = (r.get("state") or "").upper()
        y = r.get("year")
        m = r.get("month")
        if st in states and y is not None and m is not None:
            monthly_state[(y, m, st)].append(r["mortality"])
            months.add((y, m))

    out = []
    for y, m in sorted(months):
        row: Dict[str, Any] = {"year": y, "month": m}
        for st in states:
            vals = monthly_state.get((y, m, st), [])
            row[st] = round(sum(vals) / len(vals), 4) if vals else None
        out.append(row)
    return out


def build_outliers(records: List[Dict[str, Any]], top_n: int = 20) -> List[Dict[str, Any]]:
    vals = [r["mortality"] for r in records]
    if len(vals) < 3:
        return []
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    std = var ** 0.5
    if std == 0:
        return []

    out = []
    for r in records:
        z = (r["mortality"] - mean) / std
        if abs(z) >= 2.5:
            out.append(
                {
                    "facilityName": r["facilityName"],
                    "state": r["state"],
                    "zipCode": r["zipCode"],
                    "year": r["year"],
                    "month": r["month"],
                    "mortality": round(r["mortality"], 4),
                    "zScore": round(z, 3),
                }
            )
    out.sort(key=lambda x: abs(x["zScore"]), reverse=True)
    return out[:top_n]


app = FastAPI(title="CMS Dialysis Mortality Analysis")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

default_runtime_csv = CMS_FETCHED_CSV if CMS_FETCHED_CSV.exists() else DEFAULT_CSV
CSV_PATH = Path(os.getenv("CMS_DATASET_PATH", str(default_runtime_csv)))
RECORDS = load_records(CSV_PATH)


@app.get("/")
def summary_page():
    return FileResponse(BASE_DIR / "static" / "summary.html")


@app.get("/analysis")
def analysis_page():
    return FileResponse(BASE_DIR / "static" / "analysis.html")


@app.get("/api/health")
def health():
    return {"ok": True, "rows": len(RECORDS), "csv": str(CSV_PATH)}


@app.get("/api/filters")
def filters():
    years = sorted({r["year"] for r in RECORDS if r["year"] is not None})
    months = sorted({r["month"] for r in RECORDS if r["month"] is not None})
    states = sorted({r["state"] for r in RECORDS if r["state"]})
    return {"years": years, "months": months, "states": states}


@app.get("/api/summary")
def api_summary(
    year: Optional[int] = Query(default=None),
    month: Optional[int] = Query(default=None),
    state: Optional[str] = Query(default=None),
    zipCode: Optional[str] = Query(default=None),
    facility: Optional[str] = Query(default=None),
):
    key = ("summary", year, month, normalize(state).upper(), normalize(zipCode), normalize(facility).lower())
    return _cache_get_or_set(
        key,
        lambda: summarize(filter_records(RECORDS, year, month, state, zipCode, facility)),
    )


@app.get("/api/table")
def api_table(
    year: Optional[int] = Query(default=None),
    month: Optional[int] = Query(default=None),
    state: Optional[str] = Query(default=None),
    zipCode: Optional[str] = Query(default=None),
    facility: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=200),
):
    key = (
        "table",
        year,
        month,
        normalize(state).upper(),
        normalize(zipCode),
        normalize(facility).lower(),
        page,
        pageSize,
    )

    def build():
        data = filter_records(RECORDS, year, month, state, zipCode, facility)
        total = len(data)
        start = (page - 1) * pageSize
        end = start + pageSize

        rows = [
            {
                "facilityName": r["facilityName"],
                "state": r["state"],
                "zipCode": r["zipCode"],
                "year": r["year"],
                "month": r["month"],
                "mortality": round(r["mortality"], 4),
            }
            for r in data[start:end]
        ]
        return {"data": rows, "page": page, "pageSize": pageSize, "total": total}

    return _cache_get_or_set(key, build)


@app.get("/api/analysis")
def api_analysis(
    year: Optional[int] = Query(default=None),
    month: Optional[int] = Query(default=None),
    state: Optional[str] = Query(default=None),
    compareStates: Optional[str] = Query(default=None),
    zipCode: Optional[str] = Query(default=None),
    facility: Optional[str] = Query(default=None),
):
    compare_states = parse_state_list(compareStates)
    key = (
        "analysis",
        year,
        month,
        normalize(state).upper(),
        tuple(compare_states),
        normalize(zipCode),
        normalize(facility).lower(),
    )

    def build():
        # filtered_data: respects all filters including state
        filtered_data = filter_records(RECORDS, year, month, state, zipCode, facility)
        # base_scope: same filters but without state, used for national/state comparison
        base_scope = filter_records(RECORDS, year, month, None, zipCode, facility)
        result = build_analysis(filtered_data)
        result.update(build_state_vs_national(base_scope, state))
        result["sideBySide"] = build_side_by_side(base_scope, compare_states)
        result["compareMonthlyTrend"] = build_compare_monthly(base_scope, compare_states)
        result["outliers"] = build_outliers(filtered_data, top_n=20)
        return result

    return _cache_get_or_set(key, build)


@app.get("/api/export.csv")
def api_export_csv(
    year: Optional[int] = Query(default=None),
    month: Optional[int] = Query(default=None),
    state: Optional[str] = Query(default=None),
    zipCode: Optional[str] = Query(default=None),
    facility: Optional[str] = Query(default=None),
):
    data = filter_records(RECORDS, year, month, state, zipCode, facility)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["facilityName", "state", "zipCode", "year", "month", "mortality"])
    for r in data:
        writer.writerow(
            [
                r["facilityName"],
                r["state"],
                r["zipCode"],
                r["year"],
                r["month"],
                round(r["mortality"], 4),
            ]
        )
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=mortality_filtered.csv"},
    )
