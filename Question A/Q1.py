import csv
import math
from collections import defaultdict
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "bmw_global_sales_2018_2025.csv"


def corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    denx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    deny = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (denx * deny) if denx and deny else float("nan")


def load_region_series():
    # Aggregate by Year-Month-Region to avoid model-level duplication.
    rows = defaultdict(lambda: {"units": 0.0, "rev": 0.0, "bev": []})

    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            k = (int(r["Year"]), int(r["Month"]), r["Region"])
            rows[k]["units"] += float(r["Units_Sold"])
            rows[k]["rev"] += float(r["Revenue_EUR"])
            rows[k]["bev"].append(float(r["BEV_Share"]))

    region = defaultdict(list)
    for (y, m, reg), v in rows.items():
        bev = sum(v["bev"]) / len(v["bev"])
        region[reg].append((y, m, bev, v["units"], v["rev"]))

    return region


def analyze():
    results = []
    region = load_region_series()

    for reg, arr in sorted(region.items()):
        arr.sort()
        bevs = [x[2] for x in arr]
        units = [x[3] for x in arr]
        revs = [x[4] for x in arr]

        by_year = defaultdict(list)
        for y, _, b, _, _ in arr:
            by_year[y].append(b)

        years = sorted(by_year)
        yvals = [sum(by_year[y]) / len(by_year[y]) for y in years]
        growth = yvals[-1] - yvals[0]
        slope = growth / (years[-1] - years[0])

        results.append(
            {
                "region": reg,
                "corr_bev_units": round(corr(bevs, units), 4),
                "corr_bev_revenue": round(corr(bevs, revs), 4),
                "bev_growth_2018_2025": round(growth, 4),
                "bev_slope_per_year": round(slope, 4),
            }
        )

    return results


def print_summary(results):
    top_growth = max(results, key=lambda x: x["bev_growth_2018_2025"])
    top_slope = max(results, key=lambda x: x["bev_slope_per_year"])
    top_units_corr = max(results, key=lambda x: x["corr_bev_units"])
    top_rev_corr = max(results, key=lambda x: x["corr_bev_revenue"])

    print("\nSummary:")
    print(f"- Strongest absolute BEV growth (2018->2025): {top_growth['region']}")
    print(f"- Strongest BEV trend slope: {top_slope['region']}")
    print(f"- Strongest BEV vs Units correlation: {top_units_corr['region']}")
    print(f"- Strongest BEV vs Revenue correlation: {top_rev_corr['region']}")


if __name__ == "__main__":
    result_list = analyze()
    for item in result_list:
        print(item["region"], item)
    print_summary(result_list)
