# Section A - Question A

## Question
How does `BEV_Share` growth over time (2018-2025) correlate with `Units_Sold` and `Revenue_EUR` across different regions, and which region shows the strongest transition toward electrification?

## Approach
1. Aggregate the dataset at `Year-Month-Region` level.
- `Units_Sold`: sum
- `Revenue_EUR`: sum
- `BEV_Share`: mean

2. For each region, compute:
- Pearson correlation between `BEV_Share` and `Units_Sold`
- Pearson correlation between `BEV_Share` and `Revenue_EUR`
- BEV transition metrics from 2018 to 2025:
  - Absolute BEV growth: `BEV_Share(2025) - BEV_Share(2018)`
  - Annual slope: `growth / 7`

## Run
```bash
python3 "Question 1/Q1.py"
```

## Results
| Region | corr(BEV, Units) | corr(BEV, Revenue) | BEV Growth (2018->2025) | BEV Slope/Year |
|---|---:|---:|---:|---:|
| China | 0.4449 | 0.4331 | 0.1740 | 0.0249 |
| Europe | 0.3790 | 0.3740 | 0.1736 | 0.0248 |
| RestOfWorld | 0.2424 | 0.2625 | 0.1737 | 0.0248 |
| USA | 0.4873 | 0.4689 | 0.1731 | 0.0247 |

## Interpretation
1. In all regions, `BEV_Share` has a positive correlation with both `Units_Sold` and `Revenue_EUR`.
2. The strongest correlation-based linkage is in **USA** (highest values for both sales and revenue correlation).
3. The strongest pure electrification progression by BEV increase is **China** (highest absolute BEV growth and top annual slope).

## Final Answer to Question A
- **Correlation finding:** BEV growth is positively associated with both sales and revenue across all regions, strongest in **USA**.
- **Strongest transition toward electrification (time-growth definition):** **China**.
- Note: USA and China are very close overall; China leads in BEV growth, while USA leads in business-correlation strength.
