
import duckdb
import pandas as pd
from pathlib import Path
from scipy import stats
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

# Customer-level night order outcomes, including zero-order customers.
query = """
WITH night_orders AS (
    SELECT
        o.customer_id,
        COUNT(*) AS night_orders,
        SUM(o.gmv) AS gross_gmv,
        SUM(o.discount) AS discounts,
        SUM(o.delivery_fee) AS delivery_fees,
        AVG(o.gmv) AS aov,
        SUM(
            0.22 * (o.gmv - o.discount) + o.delivery_fee
            - COALESCE(c.rider_cost_per_order, 0)
            - 7
        ) AS contribution_before_store_cost
    FROM orders o
    LEFT JOIN cost_rider_by_hour c
        ON EXTRACT(HOUR FROM o.created_at_ist) = c.hour
    WHERE o.status = 'DELIVERED'
      AND o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM o.created_at_ist) BETWEEN 0 AND 3
    GROUP BY o.customer_id
)

SELECT
    a.customer_id,
    a.experiment_group,
    COALESCE(n.night_orders, 0) AS night_orders,
    COALESCE(n.gross_gmv, 0) AS gross_gmv,
    COALESCE(n.discounts, 0) AS discounts,
    COALESCE(n.delivery_fees, 0) AS delivery_fees,
    n.aov,
    COALESCE(n.contribution_before_store_cost, 0)
        AS contribution_before_store_cost
FROM experiment_assignment a
LEFT JOIN night_orders n
    ON a.customer_id = n.customer_id
"""

df = con.execute(query).fetchdf()
con.close()

groups = ["control", "free_delivery"]
control = df[df["experiment_group"] == "control"].copy()
free = df[df["experiment_group"] == "free_delivery"].copy()

# Conversion: assigned users with at least one night order.
control_conversion = (control["night_orders"] > 0).mean()
free_conversion = (free["night_orders"] > 0).mean()

# Frequency: orders per night-active customer.
control_active = control[control["night_orders"] > 0]
free_active = free[free["night_orders"] > 0]

# Per-assigned-user order counts: primary experiment outcome.
control_orders = control["night_orders"].to_numpy()
free_orders = free["night_orders"].to_numpy()

control_rate = control_orders.mean()
free_rate = free_orders.mean()
lift = (free_rate / control_rate - 1) * 100

# Welch's t-test on customer-level order counts.
test = stats.ttest_ind(
    free_orders, control_orders, equal_var=False
)

difference = free_rate - control_rate
se = np.sqrt(
    free_orders.var(ddof=1) / len(free_orders)
    + control_orders.var(ddof=1) / len(control_orders)
)
df_welch = (
    (free_orders.var(ddof=1) / len(free_orders)
     + control_orders.var(ddof=1) / len(control_orders)) ** 2
    /
    (
        (free_orders.var(ddof=1) / len(free_orders)) ** 2
        / (len(free_orders) - 1)
        +
        (control_orders.var(ddof=1) / len(control_orders)) ** 2
        / (len(control_orders) - 1)
    )
)
critical = stats.t.ppf(0.975, df_welch)
ci_low = difference - critical * se
ci_high = difference + critical * se

print("\nM4: EXPERIMENT ANALYSIS")
print("=" * 65)

print("\n1. CONVERSION")
print(f"Control:      {control_conversion:.2%}")
print(f"Free delivery:{free_conversion:.2%}")
print(f"Difference:   {(free_conversion-control_conversion)*100:.2f} percentage points")

print("\n2. ORDER FREQUENCY")
print(f"Control active-user frequency: {control_active['night_orders'].mean():.4f}")
print(f"Free active-user frequency:    {free_active['night_orders'].mean():.4f}")

print("\n3. AVERAGE ORDER VALUE")
print(f"Control:      ₹{control.loc[control['night_orders'] > 0, 'gross_gmv'].sum() / control['night_orders'].sum():.2f}")
print(f"Free delivery:₹{free.loc[free['night_orders'] > 0, 'gross_gmv'].sum() / free['night_orders'].sum():.2f}")

print("\n4. CONTRIBUTION BEFORE STORE COST")
print(f"Control total:      ₹{control['contribution_before_store_cost'].sum():,.2f}")
print(f"Free delivery total:₹{free['contribution_before_store_cost'].sum():,.2f}")
print(f"Control per assigned user:      ₹{control['contribution_before_store_cost'].mean():.2f}")
print(f"Free delivery per assigned user:₹{free['contribution_before_store_cost'].mean():.2f}")

print("\n5. PRIMARY OUTCOME: NIGHT ORDERS PER ASSIGNED USER")
print(f"Control:      {control_rate:.4f}")
print(f"Free delivery:{free_rate:.4f}")
print(f"Lift:         {lift:.2f}%")
print(f"Difference:   {difference:.4f}")
print(f"95% CI for difference: [{ci_low:.4f}, {ci_high:.4f}]")
print(f"Welch t-test p-value: {test.pvalue:.6f}")

if test.pvalue < 0.05:
    print("Result: statistically significant at the 5% level.")
else:
    print("Result: not statistically significant at the 5% level.")

print("\n6. WEEKLY NOVELTY TREND")
weekly_query = """

WITH weeks AS (
    SELECT *
    FROM generate_series(
        DATE '2026-09-28',
        DATE '2026-11-16',
        INTERVAL '7 days'
    ) AS t(week_start)
),

weekly_customer_orders AS (
    SELECT
        a.customer_id,
        a.experiment_group,
        w.week_start,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment a
    CROSS JOIN weeks w
    LEFT JOIN orders o
        ON o.customer_id = a.customer_id
       AND o.status = 'DELIVERED'
       AND o.created_at_ist >= w.week_start
       AND o.created_at_ist < w.week_start + INTERVAL '7 days'
       AND EXTRACT(HOUR FROM o.created_at_ist) BETWEEN 0 AND 3
    GROUP BY
        a.customer_id,
        a.experiment_group,
        w.week_start
)

SELECT
    experiment_group,
    week_start,
    COUNT(*) AS assigned_users,
    SUM(night_orders) AS night_orders,
    ROUND(AVG(night_orders), 4) AS night_orders_per_user
FROM weekly_customer_orders
GROUP BY experiment_group, week_start
ORDER BY week_start, experiment_group

"""

weekly = duckdb.connect(str(DB_PATH), read_only=True).execute(
    weekly_query
).fetchdf()

print(weekly.to_string(index=False))
