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


## Q6. What is the contribution margin per order for night vs day?

| Metric | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Net revenue | ₹32,53,201.95 | ₹1,97,36,432.55 |
| Rider cost | ₹17,01,894.00 | ₹50,26,270.00 |
| Packaging cost | ₹2,05,401.00 | ₹10,10,681.00 |
| Night store cost | ₹20,60,800.00 | ₹0.00 |
| Total contribution margin | -₹7,14,893.05 | ₹1,36,99,481.55 |
| Contribution margin per order | -₹24.36 | ₹94.88 |

**Finding:** Night operations have a negative contribution
margin of ₹24.36 per delivered order, while day operations
have a positive contribution margin of ₹94.88 per order.

**Method:** Net revenue is calculated as 22% of (GMV minus
discount) plus delivery fee, adjusted for linked refunds.
Rider and packaging costs are deducted. Night-store costs
are allocated across all night-enabled store-nights.

**Night-store cost validation:**
- Night-enabled stores: 16
- Calendar nights: 56
- Store-nights: 896
- Cost per store-night: ₹2,300
- Total allocated cost: ₹20,60,800

Zero-order store-nights are included in the fixed night-store
cost calculation.

**Interpretation:** Under these cost assumptions, night
operations are currently contribution-margin negative.
The business should investigate ways to improve night
order economics before expanding the service.

**SQL:** See Q6 in `sql/business_analysis.sql`.



## Q7. Which city has the most negative contribution margin per night order?

| City | Night orders | CM per night order |
|---|---:|---:|
| Hyderabad | 5,061 | -₹54.67 |
| Gurugram | 5,239 | -₹53.49 |
| Mumbai | 8,973 | -₹12.34 |
| Bengaluru | 10,070 | -₹4.69 |

**Answer:** Hyderabad has the most negative contribution
margin per night order at -₹54.67.

**Method:** Calculated city-wise night contribution margin
after deducting rider costs, packaging costs and allocated
night-store costs from net revenue. Night-store costs include
all night-enabled store-nights, including zero-order nights.

**Interpretation:** Hyderabad and Gurugram have the weakest
night unit economics. Bengaluru performs comparatively better,
but all four cities have negative night contribution margins.

**Validation:** The sum of city contribution margins is
-₹7,14,893.05, matching the Q6 overall night contribution
margin.

**SQL:** See Q7 in `sql/business_analysis.sql`.



## Q8. What is the night customer repeat rate?

| Metric | Result |
|---|---:|
| Customers with at least one night order | 8,968 |
| Customers with 2+ night orders | 7,687 |
| Night repeat rate | 85.72% |

**Answer:** 85.72% of customers who placed at least one
night order placed two or more delivered night orders.

**Method:** Grouped delivered night orders by customer ID
since 28 September 2026. Customers with at least two
night orders were classified as repeat customers.

**Interpretation:** Night customers show strong repeat
ordering behaviour. However, repeat ordering does not
necessarily mean night operations are profitable.

**SQL:** See Q8 in `sql/business_analysis.sql`.



## Q9. What is the refund rate for night vs day orders?

| Metric | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Gross GMV | ₹1,39,40,154.26 | ₹8,30,63,651.18 |
| Refunded GMV | ₹3,78,998.28 | ₹15,03,782.75 |
| Refund rate | 2.72% | 1.81% |

**Finding:** Night refund rate is 2.72%, compared with
1.81% during the day. Night is higher by 0.91 percentage
points.

**Method:** Linked refund records to their original
delivered orders using the order ID after removing the
"-R" suffix. Refunds were attributed using the original
order's timestamp. Refund rate is absolute refunded GMV
divided by gross GMV.

**Interpretation:** Night orders have a higher refunded
GMV rate than day orders. This may indicate a need to
investigate night-order quality or fulfilment issues.

**SQL:** See Q9 in `sql/business_analysis.sql`.



## Q10. How many duplicate order rows were removed?

| Duplicate type | Rows |
|---|---:|
| Exact duplicate rows | 1,133 |
| Additional repeated order-ID rows | 2,569 |
| Total duplicate rows removed | 3,702 |

**Answer:** 3,702 duplicate rows were removed.

**Method:** Used the original data-quality audit and
duplicate investigation. The repeated-order-ID total
already includes the exact duplicates, so the two
categories must not be added twice.

**SQL:** See Q10 in `sql/business_analysis.sql`.



## Q11. How many raw rows have UTC timestamps?

| Timestamp type | Raw rows |
|---|---:|
| UTC (legacy_pos) | 102,224 |
| IST (app) | 238,025 |
| **Total** | **340,249** |

**Answer:** 102,224 raw rows contain UTC timestamps.

**Method:** The `source_system` field identifies `legacy_pos` records as UTC and `app` records as IST. UTC timestamps were converted to IST during data cleaning for consistent analysis.



## Q12. What is the impact of free delivery on night orders per assigned user?

| Experiment group | Assigned users | Night orders | Night orders per user |
|---|---:|---:|---:|
| Control | 20,902 | 13,589 | 0.6501 |
| Free delivery | 21,098 | 15,754 | 0.7467 |

**Percentage lift: 14.86%**

**Answer:** Users assigned to free delivery generated 0.7467 night orders per user, compared with 0.6501 for the control group. This represents a 14.86% positive lift in night orders per assigned user.

**Method:** Counted delivered orders between 00:00 and 04:00 IST from 28 September 2026 onward. Joined the experiment assignment table with night orders using a LEFT JOIN so users with zero night orders were included.














### City spelling normalisation

The raw dataset contained 13 distinct city representations for four actual cities. Variations included alternative spellings, abbreviations, lowercase values and trailing spaces.

| Standard city | Rows after normalisation |
|---|---:|
| Bengaluru | 115,003 |
| Mumbai | 104,103 |
| Gurugram | 60,956 |
| Hyderabad | 60,187 |
| Total | 340,249 |

**Rows requiring normalisation:** 102,359.

**Fix:** Trimmed leading/trailing whitespace, converted values to lowercase for matching, mapped alternative spellings and abbreviations to the four standard city names, and restored standard city labels.

**Validation:** Zero unmapped city values remained after normalisation.



## M4. Free Delivery Experiment Readout

### 1. Baseline balance

The experiment included 20,902 control users and 21,098 free-delivery users.

| Baseline metric | Control | Free delivery |
|---|---:|---:|
| Average signup tenure (days) | 256.569 | 253.617 |
| Average pre-experiment delivered orders | 3.414 | 3.408 |

| Balance test | Result |
|---|---:|
| Signup tenure SMD | 0.0255 |
| Pre-orders SMD | 0.0021 |
| City chi-square p-value | 0.492489 |

The observed baseline characteristics were well balanced. Both numeric standardised mean differences were below 0.10, and city distribution showed no statistically significant imbalance. These checks support comparability but do not independently prove random assignment.

### 2. Experiment outcomes

Differences and confidence intervals below are calculated as free delivery minus control.

| Metric | Control | Free delivery | Difference | 95% CI | p-value |
|---|---:|---:|---:|---:|---:|
| Conversion rate | 21.18% | 21.53% | +0.35 pp | [-0.43, +1.14] pp | 0.3773 |
| Night orders per assigned user | 0.6501 | 0.7467 | +0.0966 | [0.0670, 0.1262] | <0.001 |
| Orders per active night customer | 3.0703 | 3.4685 | +0.3982 | [0.3291, 0.4674] | <0.001 |
| Customer-level AOV among active customers | ₹474.34 | ₹473.89 | -₹0.45 | [-₹6.45, ₹5.56] | 0.8845 |
| Contribution per assigned user | ₹40.30 | ₹27.82 | -₹12.48 | [-₹14.16, -₹10.80] | <0.001 |

The primary outcome, night orders per assigned user, increased by 14.85% under free delivery. This difference was statistically significant.

Conversion and AOV differences were not statistically significant. The experiment therefore provides stronger evidence of increased ordering frequency than of increased customer conversion or order value.

### 3. Contribution impact

| Metric | Control | Free delivery |
|---|---:|---:|
| Total contribution before store costs | ₹842,317.99 | ₹586,968.58 |
| Contribution per assigned user | ₹40.30 | ₹27.82 |
| Contribution per night order | ₹61.99 | ₹37.26 |

Contribution includes the recorded delivery fee and deducts rider and packaging costs. Fixed night-store costs are excluded because they are shared operating costs and have not been allocated between experiment groups.

Free delivery generated more night orders but lower contribution per assigned user. The delivery-fee waiver therefore creates a material unit-economics trade-off.

### 4. Delivery-fee verification

The recorded delivery fees confirm that the treatment was applied:

| Experiment group | Average delivery fee |
|---|---:|
| Control | ₹25.00 |
| Free delivery | ₹0.00 |

### 5. Weekly trend and possible novelty effect


The initial treatment advantage narrowed over the observation period and was almost absent in the final week.

A Poisson Generalized Estimating Equations (GEE) model was fitted using customer-level weekly night-order counts to account for repeated observations from the same customer.

| Model detail | Result |
|---|---:|
| Unique customers | 42,000 |
| Weekly observations | 336,000 |
| Model | Poisson GEE |
| Dependence structure | Exchangeable |
| Interaction chi-square | 62.06 |
| Degrees of freedom | 7 |
| Treatment × week p-value | 5.85 × 10⁻¹¹ |

The treatment-by-week interaction was statistically significant (p < 0.001), indicating that the free-delivery effect changed across the observed weeks. The negative interaction coefficients relative to the first week and narrowing weekly order-rate gap are consistent with a possible novelty effect.

**Limitation:** This test establishes that the treatment effect varied over time, but does not establish why it changed.


### 6. Experiment conclusion

Free delivery significantly increased night orders per assigned user by 14.85%, but reduced contribution per assigned user by ₹12.48 before fixed store costs. Conversion and AOV did not show statistically significant improvements.

The results do not support expanding free delivery across all night orders without further unit-economics evaluation. A targeted or limited experiment may be considered, with ongoing measurement of incremental contribution and whether the demand uplift persists.
