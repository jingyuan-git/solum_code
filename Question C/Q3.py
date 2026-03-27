import csv
import math
from collections import defaultdict
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "bmw_global_sales_2018_2025.csv"


def mean(values):
    return sum(values) / len(values)


def corr(xs, ys):
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    denx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    deny = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (denx * deny) if denx and deny else float("nan")


def load_aggregated():
    # Aggregate at Year-Month-Region level from model-level records.
    agg = defaultdict(lambda: {"units": 0.0, "rev": 0.0, "gdp": [], "fuel": []})

    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (int(row["Year"]), int(row["Month"]), row["Region"])
            agg[key]["units"] += float(row["Units_Sold"])
            agg[key]["rev"] += float(row["Revenue_EUR"])
            agg[key]["gdp"].append(float(row["GDP_Growth"]))
            agg[key]["fuel"].append(float(row["Fuel_Price_Index"]))

    out = []
    for (year, month, region), v in agg.items():
        out.append(
            (
                year,
                month,
                region,
                v["units"],
                v["rev"],
                mean(v["gdp"]),
                mean(v["fuel"]),
            )
        )
    return out


def main():
    rows = load_aggregated()

    month_region = defaultdict(lambda: {"units": [], "rev": []})
    region_series = defaultdict(lambda: {"units": [], "rev": [], "gdp": [], "fuel": []})

    for _y, m, region, units, rev, gdp, fuel in rows:
        month_region[(region, m)]["units"].append(units)
        month_region[(region, m)]["rev"].append(rev)

        region_series[region]["units"].append(units)
        region_series[region]["rev"].append(rev)
        region_series[region]["gdp"].append(gdp)
        region_series[region]["fuel"].append(fuel)

    print("Seasonality by region (month-level):")
    for region in sorted(region_series.keys()):
        monthly_units = []
        monthly_rev = []

        for m in range(1, 13):
            monthly_units.append((m, mean(month_region[(region, m)]["units"])))
            monthly_rev.append((m, mean(month_region[(region, m)]["rev"])))

        unit_vals = [v for _, v in monthly_units]
        rev_vals = [v for _, v in monthly_rev]

        unit_peak = max(monthly_units, key=lambda t: t[1])
        unit_trough = min(monthly_units, key=lambda t: t[1])
        rev_peak = max(monthly_rev, key=lambda t: t[1])
        rev_trough = min(monthly_rev, key=lambda t: t[1])

        unit_strength = (max(unit_vals) - min(unit_vals)) / mean(unit_vals)
        rev_strength = (max(rev_vals) - min(rev_vals)) / mean(rev_vals)

        print(
            f"- {region}: "
            f"Units peak M{unit_peak[0]} ({unit_peak[1]:.2f}), trough M{unit_trough[0]} ({unit_trough[1]:.2f}), seasonality={unit_strength:.3f}; "
            f"Revenue peak M{rev_peak[0]} ({rev_peak[1]:.2f}), trough M{rev_trough[0]} ({rev_trough[1]:.2f}), seasonality={rev_strength:.3f}"
        )

    print("\nInteraction with economic indicators (corr by region):")
    for region, s in sorted(region_series.items()):
        c_units_gdp = corr(s["units"], s["gdp"])
        c_units_fuel = corr(s["units"], s["fuel"])
        c_rev_gdp = corr(s["rev"], s["gdp"])
        c_rev_fuel = corr(s["rev"], s["fuel"])

        print(
            f"- {region}: "
            f"corr(Units,GDP)={c_units_gdp:.3f}, corr(Units,Fuel)={c_units_fuel:.3f}, "
            f"corr(Revenue,GDP)={c_rev_gdp:.3f}, corr(Revenue,Fuel)={c_rev_fuel:.3f}"
        )


if __name__ == "__main__":
    main()
