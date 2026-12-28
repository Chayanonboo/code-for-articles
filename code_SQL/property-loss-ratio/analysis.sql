-- Property insurance loss ratio, Australia, FY2005-FY2010
-- Tested on SQLite 3.45 (sqlite3 command line). Run from this folder:  sqlite3 < analysis.sql
-- Loss ratio = claims incurred / premium written. Above 100%, claims exceed premium.

-- ---------------------------------------------------------------- load
.mode csv
.import data/premium.csv premium
.import data/claims.csv claims
.import data/building_claims_summary.csv building
.mode box

-- ---------------------------------------------------------------- 0. clean
-- APRA publishes rolling 12-month totals every half-year, so adding every
-- period would count each month twice. Keep the June year-ends only.
CREATE VIEW property AS
SELECT CASE p.class WHEN 'Fire and ISR' THEN 'Commercial' ELSE 'Home' END AS line,
       CASE p.state WHEN 'NSWACT' THEN 'NSW+ACT' ELSE p.state END         AS region,
       CAST(substr(p.period, 1, 4) AS INTEGER)                            AS fy,
       CAST(p.premium_m AS REAL)                                          AS premium,
       CAST(c.claims_m  AS REAL)                                          AS claims
FROM premium AS p
JOIN claims  AS c USING (class, state, period)
WHERE p.class IN ('Houseowners/householders', 'Fire and ISR')
  AND p.state <> 'Total'
  AND substr(p.period, 5, 2) = '06';

.print "\n0. Check: 2 lines x 7 regions x 6 years = 84 rows"
SELECT COUNT(*) AS row_count, COUNT(DISTINCT region) AS regions, MIN(fy) AS first_fy, MAX(fy) AS last_fy
FROM property;

-- ---------------------------------------------------------------- 1. overall
-- Sum first, divide after: a plain average of regional ratios would give
-- tiny regions the same weight as New South Wales.
.print "\n1. Loss ratio by property type (A$ million)"
SELECT line, SUM(premium) AS premium, SUM(claims) AS claims,
       ROUND(100.0 * SUM(claims) / SUM(premium), 1) AS loss_ratio_pct
FROM property GROUP BY line
UNION ALL
SELECT 'Total', SUM(premium), SUM(claims), ROUND(100.0 * SUM(claims) / SUM(premium), 1)
FROM property;

-- ---------------------------------------------------------------- 2. where
.print "\n2. The five worst line-region pairs of 14"
WITH cell AS (
  SELECT line, region, SUM(premium) AS premium, SUM(claims) AS claims,
         SUM(claims) / SUM(premium) AS lr
  FROM property GROUP BY line, region
)
SELECT RANK() OVER (ORDER BY lr DESC) AS rank, line, region, premium, claims,
       ROUND(100 * lr, 1) AS loss_ratio_pct
FROM cell ORDER BY rank LIMIT 5;

-- ---------------------------------------------------------------- 3. share
.print "\n3. Share of premium against share of claims"
SELECT region,
       ROUND(100.0 * SUM(premium) / SUM(SUM(premium)) OVER (), 1) AS premium_share_pct,
       ROUND(100.0 * SUM(claims)  / SUM(SUM(claims))  OVER (), 1) AS claims_share_pct,
       ROUND(100.0 * SUM(claims)  / SUM(premium), 1)              AS loss_ratio_pct
FROM property GROUP BY region ORDER BY loss_ratio_pct DESC;

-- ---------------------------------------------------------------- 4. when
.print "\n4. Loss ratio by year, with the change from the year before (points)"
WITH yearly AS (
  SELECT line, fy, 100.0 * SUM(claims) / SUM(premium) AS lr
  FROM property GROUP BY line, fy
)
SELECT line, fy, ROUND(lr, 1) AS loss_ratio_pct,
       ROUND(lr - LAG(lr) OVER (PARTITION BY line ORDER BY fy), 1) AS change_pts
FROM yearly ORDER BY line, fy;

-- ---------------------------------------------------------------- 5. one bad year
.print "\n5. What each pair looks like without its worst year (top 5 by gap)"
WITH ranked AS (
  SELECT *, claims / premium AS lr,
         ROW_NUMBER() OVER (PARTITION BY line, region ORDER BY claims / premium DESC) AS rn
  FROM property
)
SELECT line, region,
       MAX(CASE WHEN rn = 1 THEN fy END)                    AS worst_fy,
       ROUND(100 * MAX(lr), 1)                              AS worst_year_pct,
       ROUND(100.0 * SUM(claims) / SUM(premium), 1)         AS all_years_pct,
       ROUND(100.0 * SUM(CASE WHEN rn > 1 THEN claims END)
                   / SUM(CASE WHEN rn > 1 THEN premium END), 1) AS without_worst_pct
FROM ranked GROUP BY line, region
ORDER BY all_years_pct - without_worst_pct DESC LIMIT 5;

.print "\n5b. Every region-year above 100%"
SELECT line, region, fy, premium, claims, ROUND(100 * claims / premium, 1) AS loss_ratio_pct
FROM property WHERE claims > premium ORDER BY loss_ratio_pct DESC;

-- ---------------------------------------------------------------- 6. which buildings
-- A separate dataset from another market: 7,160 building policies, grouped.
-- It records whether a policy claimed, not how much.
.print "\n6. Claim rate by building size"
SELECT size_band, SUM(policies) AS policies, SUM(claims) AS claims,
       ROUND(100.0 * SUM(claims) / SUM(policies), 1)                 AS claim_rate_pct,
       ROUND(100.0 * SUM(policies) / SUM(SUM(policies)) OVER (), 1)  AS policy_share_pct,
       ROUND(100.0 * SUM(claims) / SUM(SUM(claims)) OVER (), 1)      AS claim_share_pct
FROM building GROUP BY size_band ORDER BY size_band;
