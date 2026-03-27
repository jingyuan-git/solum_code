# Section A - Question B

## Question
Which models demonstrate the highest price elasticity, based on changes in `Avg_Price_EUR` vs `Units_Sold`, and how does this vary across economic conditions (`GDP_Growth` levels)?

## Method
1. Build a panel by model-region-month.
2. Compute month-over-month log changes within each model-region series:
- `dlnP = ln(Avg_Price_EUR_t) - ln(Avg_Price_EUR_{t-1})`
- `dlnQ = ln(Units_Sold_t) - ln(Units_Sold_{t-1})`
3. Estimate price elasticity by OLS slope in:
- `dlnQ = a + b * dlnP`
- `b` is elasticity (more negative => higher price sensitivity).
4. Split `GDP_Growth` into terciles (`Low`, `Mid`, `High`) and re-estimate by condition.

## Run
```bash
python3 "Question 2/Q2.py"
```

## Main Results
### Overall model elasticity (negative values only)
- MINI: **-1.0987**
- iX: **-0.9917**
- i4: **-0.6892**
- 5 Series: **-0.5968**
- 3 Series: -0.0370

Interpretation: `MINI` is the most price-elastic model overall.

### Elasticity by GDP condition
- Low GDP: strongest negative elasticity is **iX (-3.0098)**
- Mid GDP: strongest negative elasticity is **X7 (-4.6238)**, then **5 Series (-3.9258)**
- High GDP: strongest negative elasticity is **i4 (-2.2987)**, close to **3 Series (-2.2975)**

## Conclusion
1. The highest overall price-elastic model is **MINI**.
2. Price elasticity changes substantially across macroeconomic conditions.
3. The most sensitive model is not fixed across GDP regimes:
- Low GDP: iX
- Mid GDP: X7 / 5 Series
- High GDP: i4 / 3 Series

This indicates model-level demand response to price is state-dependent and should be priced differently under different economic conditions.
