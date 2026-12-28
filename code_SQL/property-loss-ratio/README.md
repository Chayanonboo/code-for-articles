# Property Insurance Loss Ratio Analysis in SQL

Where did the Australian property insurance market lose money between FY2005 and FY2010, and was it every year or one bad year? Answered with SQL on public data.

- Article (Thai): https://chayanonboo.com/2026/12/24/6-insights-property-insurance-loss-ratio-sql/
- Dashboard: https://chayanonboo.github.io/Chayanon_Boonthanom_Portfolio/dashboards/#property

## Files

| File | What it is |
|---|---|
| [analysis.sql](analysis.sql) | Loads the data, cleans it and runs every query |
| [results.txt](results.txt) | Output of `analysis.sql` |
| `data/premium.csv`, `data/claims.csv` | Premium and claims by class, state and half-year (A$ million) |
| `data/building_claims_summary.csv` | 7,160 building policies, counted by size, type and area |

## Run

Needs only SQLite 3.25 or later (for window functions and `.import`; box output needs 3.33).

```bash
cd code_SQL/property-loss-ratio
sqlite3 < analysis.sql
```

## Findings

| Question | SQL used | Answer |
|---|---|---|
| Overall loss ratio | `SUM`, `UNION ALL` | **65.0%** (home 67.7%, commercial 61.2%) |
| Worst line and region | CTE, `RANK()` | Queensland commercial, **114.4%** |
| Who pays more than their share | `SUM() OVER ()` | Queensland: 17.6% of premium, 24.5% of claims |
| Which year moved most | `LAG()` | Commercial FY2008, up 53.9 points to 110.2% |
| Is it one bad year | `ROW_NUMBER()`, `CASE` | Queensland commercial falls to **63.4%** without FY2008 |
| Which buildings claim | `SUM() OVER ()` | The largest fifth: 45.9% claimed, 39.7% of all claims |

![Loss ratio by region and year](charts/property-sql-heatmap.png)

## Limits

- Market totals before reinsurance, so this is not any insurer's profit.
- Premium is written, not earned. Small regions such as NT and TAS swing widely.
- The building data comes from a different market and records whether a policy claimed, not how much.

## Data sources

- APRA Half-Yearly General Insurance Bulletin, through the R package [CASdatasets](https://github.com/dutangc/CASdatasets) (`ausNLHYPremByState`, `ausNLHYClaimByState`), exported to CSV.
- Data Science Nigeria "Insurance Prediction" challenge (Zindi), published here as counts only.

A Python version with a risk-scoring model is in [code_Python/property-loss-ratio](../../code_Python/property-loss-ratio).
