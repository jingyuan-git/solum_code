# Question E - Mortality Analysis App

## Data Source (as required)
This implementation uses the CMS Provider Data database dataset:
- `dataset_id`: `23ew-n7w9`
- query endpoint pattern: `/provider-data/api/1/datastore/query/{datasetId}/{index}`

Fetch command used in this project:
```bash
python3 "Question E/fetch_cms_data.py" --dataset-id 23ew-n7w9 --index 0 --output "Question E/data/cms_dialysis.csv"
```

## What Is Built

Backend (FastAPI):
- `GET /api/summary`
- `GET /api/table` (pagination: `page`, `pageSize`)
- `GET /api/analysis`
- `GET /api/export.csv` (export current filtered result)
- `GET /api/filters` (years/months/states)

Filters supported on all main APIs:
- `year`, `month`, `state`, `zipCode`, `facility`

Frontend pages:
- `/` summary page
- `/analysis` analysis page

Bonus completed:
- Export filtered results (CSV)
- National vs state average comparison
- Basic performance optimization (server-side TTL cache + frontend input debounce)
- Compare multiple states side-by-side (`compareStates`, e.g. `CA,TX,NY`)
  - Includes both per-state averages and monthly side-by-side table
- Highlight outliers (z-score based, `|z| >= 2.5`)

## Data Handling
- Parse date columns and derive `year`/`month`.
- Skip missing/invalid mortality values.
- Sort correctly for top 10 highest/lowest.
- Keep response shape consistent.
- Implement table pagination.

Fields verified against `cms_dialysis.csv`:
- `facility_name`, `state`, `zip_code`, `mortality_rate_facility`, `smr_date`

## Run

1. Install dependencies
```bash
pip3 install -r "Question E/requirements.txt"
```

2. Pull CMS dataset (if not already pulled)
```bash
python3 "Question E/fetch_cms_data.py" --dataset-id 23ew-n7w9 --index 0 --output "Question E/data/cms_dialysis.csv"
```

3. Start server
```bash
uvicorn app:app --app-dir "Question E" --reload
```

4. Open
- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/analysis`

## File Map
```text
Question E/
  app.py
  fetch_cms_data.py
  requirements.txt
  data/
    cms_dialysis.csv
  static/
    summary.html
    analysis.html
    summary.js
    analysis.js
    styles.css
```
