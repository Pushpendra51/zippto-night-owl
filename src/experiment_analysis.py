
import duckdb
import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH night_orders AS (
    SELECT
        o.customer_id,
        COUNT(*) AS night_orders,
        SUM(o.gmv) AS gross_gmv,
        AVG(o.gmv) AS customer_aov,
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
    n.customer_aov,
    COALESCE(n.contribution_before_store_cost, 0)
        AS contribution_before_store_cost
FROM experiment_assignment a
LEFT JOIN night_orders n
    ON a.customer_id = n.customer_id
"""

df = con.execute(query).fetchdf()
con.close()

control = df[df["experiment_group"] == "control"].copy()
free = df[df["experiment_group"] == "free_delivery"].copy()


# Welch confidence interval and test for difference in means.
def compare_means(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    difference = b.mean() - a.mean()

    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)

    df_welch = (va + vb) ** 2 / (
        va**2 / (len(a) - 1) + vb**2 / (len(b) - 1)
    )

    critical = stats.t.ppf(0.975, df_welch)
    low = difference - critical * se
    high = difference + critical * se

    test = stats.ttest_ind(a, b, equal_var=False)

    return difference, low, high, test.pvalue


def print_comparison(label, control_values, free_values):
    diff, low, high, p = compare_means(
        control_values, free_values
    )

    print(f"\n{label}")
    print(f"Control mean:       {np.mean(control_values):.4f}")
    print(f"Free delivery mean: {np.mean(free_values):.4f}")
    print(f"Difference (free - control): {diff:.4f}")
    print(f"95% CI: [{low:.4f}, {high:.4f}]")
    print(f"Welch p-value: {p:.6g}")


print("\nM4: EXPERIMENT ANALYSIS")
print("=" * 65)

print("\nGROUP SIZES")
print("Control:", len(control))
print("Free delivery:", len(free))


# 1. Conversion: at least one night order.
control_conversion = (control["night_orders"] > 0).astype(int)
free_conversion = (free["night_orders"] > 0).astype(int)

print_comparison(
    "1. CONVERSION RATE",
    control_conversion,
    free_conversion
)

print(
    "Control conversion:",
    f"{control_conversion.mean():.2%}"
)
print(
    "Free delivery conversion:",
    f"{free_conversion.mean():.2%}"
)


# 2. Frequency per assigned user (primary outcome).
control_orders = control["night_orders"].to_numpy()
free_orders = free["night_orders"].to_numpy()

print_comparison(
    "2. NIGHT ORDERS PER ASSIGNED USER",
    control_orders,
    free_orders
)

control_rate = control_orders.mean()
free_rate = free_orders.mean()

lift = (free_rate / control_rate - 1) * 100

print(f"Relative lift: {lift:.2f}%")


# 3. Frequency among active customers (conditional metric).
control_active = control[control["night_orders"] > 0]
free_active = free[free["night_orders"] > 0]

print_comparison(
    "3. ORDERS PER ACTIVE NIGHT CUSTOMER",
    control_active["night_orders"],
    free_active["night_orders"]
)


# 4. AOV among customers who placed night orders.
print_comparison(
    "4. CUSTOMER-LEVEL AOV AMONG ACTIVE CUSTOMERS",
    control_active["customer_aov"].dropna(),
    free_active["customer_aov"].dropna()
)

print(
    "Control total-order AOV: ₹",
    round(control["gross_gmv"].sum() /
          control["night_orders"].sum(), 2)
)
print(
    "Free delivery total-order AOV: ₹",
    round(free["gross_gmv"].sum() /
          free["night_orders"].sum(), 2)
)


# 5. Contribution margin before fixed store costs.
print_comparison(
    "5. CONTRIBUTION PER ASSIGNED USER",
    control["contribution_before_store_cost"],
    free["contribution_before_store_cost"]
)

print(
    "Control total contribution: ₹",
    round(control["contribution_before_store_cost"].sum(), 2)
)
print(
    "Free delivery total contribution: ₹",
    round(free["contribution_before_store_cost"].sum(), 2)
)

print(
    "Control contribution per order: ₹",
    round(
        control["contribution_before_store_cost"].sum()
        / control["night_orders"].sum(), 2
    )
)

print(
    "Free delivery contribution per order: ₹",
    round(
        free["contribution_before_store_cost"].sum()
        / free["night_orders"].sum(), 2
    )
)


# 6. Weekly novelty trend.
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

con = duckdb.connect(str(DB_PATH), read_only=True)
weekly = con.execute(weekly_query).fetchdf()
con.close()

print("\n6. WEEKLY NOVELTY TREND")
print(weekly.to_string(index=False))

print("\nIMPORTANT:")
print("AOV and active-customer frequency are conditional metrics.")
print("Contribution figures exclude fixed night-store costs.")
print("Welch tests compare customer-level outcomes between groups.")
print("Baseline balance checks do not prove random assignment.")
