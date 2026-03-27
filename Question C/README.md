# Section A - Question C

## Question
Can we identify seasonal patterns (Month-level trends) in `Revenue_EUR` and `Units_Sold`, and do these patterns interact differently with regional economic indicators (`GDP_Growth`, `Fuel_Price_Index`)?

## Method
1. Aggregate records at `Year-Month-Region` level:
- `Units_Sold`: sum
- `Revenue_EUR`: sum
- `GDP_Growth`: mean
- `Fuel_Price_Index`: mean

2. Seasonal pattern detection:
- Compute average `Units_Sold` and `Revenue_EUR` for each month (1-12) by region.
- Identify peak/trough month and seasonality strength:
  - `(max_monthly_value - min_monthly_value) / average_monthly_value`

3. Economic interaction:
- For each region, compute correlations:
  - `corr(Units_Sold, GDP_Growth)`
  - `corr(Units_Sold, Fuel_Price_Index)`
  - `corr(Revenue_EUR, GDP_Growth)`
  - `corr(Revenue_EUR, Fuel_Price_Index)`

## Run
```bash
python3 "Question 3/Q3.py"
```

## Results
### Seasonality patterns
- China:
  - Units peak: Month 3, trough: Month 1, seasonality strength: 0.353
  - Revenue peak: Month 3, trough: Month 1, seasonality strength: 0.331
- Europe:
  - Units peak: Month 12, trough: Month 1, seasonality strength: 0.346
  - Revenue peak: Month 12, trough: Month 10, seasonality strength: 0.364
- RestOfWorld:
  - Units peak: Month 6, trough: Month 4, seasonality strength: 0.271
  - Revenue peak: Month 6, trough: Month 4, seasonality strength: 0.289
- USA:
  - Units peak: Month 6, trough: Month 8, seasonality strength: 0.302
  - Revenue peak: Month 6, trough: Month 8, seasonality strength: 0.313

### Interaction with economic indicators (correlation)
- China: `Units~GDP=0.159`, `Units~Fuel=0.414`, `Revenue~GDP=0.167`, `Revenue~Fuel=0.404`
- Europe: `Units~GDP=-0.149`, `Units~Fuel=0.360`, `Revenue~GDP=-0.124`, `Revenue~Fuel=0.354`
- RestOfWorld: `Units~GDP=-0.093`, `Units~Fuel=0.248`, `Revenue~GDP=-0.115`, `Revenue~Fuel=0.281`
- USA: `Units~GDP=-0.082`, `Units~Fuel=0.504`, `Revenue~GDP=-0.080`, `Revenue~Fuel=0.484`

## Conclusion
1. Clear month-level seasonality exists in both `Units_Sold` and `Revenue_EUR` across all regions.
2. Peak months differ by region (China M3, Europe M12, USA/RestOfWorld M6), showing region-specific seasonal demand structure.
3. Interaction with macro indicators is region-dependent:
- `Fuel_Price_Index` has consistently positive correlation with both Units and Revenue in all regions, strongest in USA.
- `GDP_Growth` effects are mixed: mildly positive in China but mildly negative in Europe/USA/RestOfWorld.

Therefore, seasonal planning should be region-specific, and macro sensitivity assumptions should not be transferred directly across regions.
