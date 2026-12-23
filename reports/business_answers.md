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