# Zippto Night Owl – Business Analysis Report

## Q1. Total Delivered Orders

**Business Question:** How many delivered orders remain after cleaning across all 16 weeks?

**SQL Query:**
```sql
SELECT
    COUNT(*) AS delivered_orders
FROM orders
WHERE status = 'DELIVERED';
```

**Final Answer: 316,981 delivered orders**

**Analysis:**

After removing duplicate records and test orders, the cleaned dataset contains 316,981 unique delivered orders across the 16-week period.

**Validation:** Executed and verified using DuckDB.

**Status:** Completed.



---

## Q2. Net GMV by City Since Launch

**Business Question:** Which city generated the highest net GMV since launch?

**Launch Date:** 28 September 2026

**Methodology:**
Net GMV = Delivered Order GMV + Negative Refund GMV.

Refund records were matched to original delivered orders
by removing the `-R` suffix from refund order IDs.

| Rank | City | Delivered Orders | Gross GMV (₹) | Refund GMV (₹) | Net GMV (₹) |
|---|---|---:|---:|---:|---:|
| 1 | Bengaluru | 58,749 | 32,768,928.70 | -645,156.96 | 32,123,771.74 |
| 2 | Mumbai | 53,326 | 29,750,190.00 | -586,162.51 | 29,164,027.49 |
| 3 | Gurugram | 31,009 | 17,351,666.92 | -334,294.26 | 17,017,372.66 |
| 4 | Hyderabad | 30,642 | 17,133,019.82 | -317,167.30 | 16,815,852.52 |

**Final Answer:** Bengaluru generated the highest net GMV of ₹32,123,771.74.

**Business Insight:** Bengaluru leads the four cities in net GMV, followed by Mumbai. Revenue generation alone does not establish profitability; contribution margin must also be evaluated.

**Validation:** Calculated using DuckDB SQL.

**Status:** Completed.


## Q3. What share of delivered orders happen at night?

**Answer: 16.89%**

| Metric | Result |
|---|---:|
| Total delivered orders since launch | 173,726 |
| Night delivered orders (00:00–04:00 IST) | 29,343 |
| Night order share | 16.89% |

**Method:** Considered delivered orders from 28 September 2026 onwards.
Night orders are those placed between 00:00 and 03:59 IST.

**Interpretation:** Around 16.89% of delivered orders since launch
were placed during the night window.

**SQL:** See Q3 in `sql/business_analysis.sql`.


## Q4. What is the AOV for night orders versus day orders?

| Metric | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Total GMV | ₹1,39,40,154.26 | ₹8,30,63,651.18 |
| Average order value | ₹475.08 | ₹575.30 |

**Finding:** Night AOV is ₹100.22 lower than day AOV,
approximately 17.42% lower.

**Method:** AOV is calculated as total GMV divided by
delivered orders. Night is defined as 00:00–03:59 IST;
day is 04:00–23:59 IST. Only delivered orders since
28 September 2026 are included.

**Interpretation:** Customers place lower-value orders
on average during the night. AOV alone does not establish
whether night operations are profitable.

**SQL:** See Q4 in `sql/business_analysis.sql`.


## Q5. What percentage of night vs day orders are delivered on time?

| Metric | Night | Day |
|---|---:|---:|
| Total delivered orders | 29,343 | 144,383 |
| On-time orders | 23,566 | 96,136 |
| On-time percentage | 80.31% | 66.58% |

**Finding:** Night on-time delivery is 13.73 percentage points
higher than day on-time delivery.

**Method:** An order is on time when delivered_minutes is less
than or equal to promised_minutes. Only delivered orders since
28 September 2026 are included.

**Interpretation:** Night orders currently show better delivery
punctuality than day orders. This comparison does not establish
the reason for the difference.

**SQL:** See Q5 in `sql/business_analysis.sql`.