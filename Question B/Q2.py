import csv
import math
from collections import defaultdict
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "bmw_global_sales_2018_2025.csv"


def quantile(values, q):
    values = sorted(values)
    i = (len(values) - 1) * q
    lo = int(i)
    hi = min(lo + 1, len(values) - 1)
    frac = i - lo
    return values[lo] * (1 - frac) + values[hi] * frac


def slope(points, min_points=20):
    # OLS slope for y = a + b*x
    n = len(points)
    if n < min_points:
        return None
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    den = sum((x - mx) ** 2 for x, _ in points)
    if den == 0:
        return None
    num = sum((x - mx) * (y - my) for x, y in points)
    return num / den


def load_rows():
    rows = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            model = row["Model"]
            region = row["Region"]
            year = int(row["Year"])
            month = int(row["Month"])
            price = float(row["Avg_Price_EUR"])
            units = float(row["Units_Sold"])
            gdp = float(row["GDP_Growth"])
            if price > 0 and units > 0:
                rows.append((model, region, year, month, price, units, gdp))
    return rows


def gdp_bucket_builder(rows):
    gdp_vals = [r[-1] for r in rows]
    q1 = quantile(gdp_vals, 1 / 3)
    q2 = quantile(gdp_vals, 2 / 3)

    def bucket(g):
        if g <= q1:
            return "Low GDP"
        if g <= q2:
            return "Mid GDP"
        return "High GDP"

    return bucket, q1, q2


def build_differenced_points(rows, bucket_fn):
    # Build month-over-month log differences within each (model, region) panel.
    panel = defaultdict(list)
    for model, region, year, month, price, units, gdp in rows:
        panel[(model, region)].append((year, month, price, units, gdp))

    by_model = defaultdict(list)
    by_model_gdp = defaultdict(list)

    for (model, _region), arr in panel.items():
        arr.sort(key=lambda x: (x[0], x[1]))
        for i in range(1, len(arr)):
            _y, _m, p, q, g = arr[i]
            _py, _pm, pp, pq, _pg = arr[i - 1]
            dlp = math.log(p) - math.log(pp)
            if dlp == 0:
                continue
            dlq = math.log(q) - math.log(pq)
            by_model[model].append((dlp, dlq))
            by_model_gdp[(model, bucket_fn(g))].append((dlp, dlq))

    return by_model, by_model_gdp


def main():
    rows = load_rows()
    bucket_fn, q1, q2 = gdp_bucket_builder(rows)
    by_model, by_model_gdp = build_differenced_points(rows, bucket_fn)

    overall = []
    for model, pts in by_model.items():
        beta = slope(pts)
        if beta is not None:
            overall.append((model, beta, len(pts)))

    overall_neg = sorted([x for x in overall if x[1] < 0], key=lambda t: abs(t[1]), reverse=True)

    print("GDP tercile cutoffs:")
    print(f"- Low <= {q1:.4f}")
    print(f"- Mid <= {q2:.4f}")
    print("- High > Mid cutoff")

    print("\nTop models by overall negative price elasticity (more negative = more elastic):")
    for model, beta, n in overall_neg[:8]:
        print(f"- {model}: elasticity={beta:.4f}, observations={n}")

    print("\nTop negative elasticity by GDP condition:")
    for gdp_name in ["Low GDP", "Mid GDP", "High GDP"]:
        vals = []
        for model in sorted(set(m for m, _ in by_model_gdp.keys() if _ == gdp_name)):
            beta = slope(by_model_gdp[(model, gdp_name)])
            n = len(by_model_gdp[(model, gdp_name)])
            if beta is not None and beta < 0:
                vals.append((model, beta, n))
        vals.sort(key=lambda t: abs(t[1]), reverse=True)
        print(f"- {gdp_name}:")
        for model, beta, n in vals[:5]:
            print(f"  {model}: elasticity={beta:.4f}, observations={n}")


if __name__ == "__main__":
    main()
