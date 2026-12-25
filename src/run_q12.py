import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
),

group_results AS (
    SELECT
        a.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_order_count, 0)) AS night_orders
    FROM experiment_assignment a
    LEFT JOIN night_orders n
        ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
)

SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(
        night_orders * 1.0 / assigned_users, 4
    ) AS night_orders_per_user
FROM group_results
ORDER BY experiment_group;
"""

results = con.execute(query).fetchdf()

print("Q12: FREE-DELIVERY EXPERIMENT")
print("=" * 60)
print(results.to_string(index=False))

free_rate = results.loc[
    results["experiment_group"] == "free_delivery",
    "night_orders_per_user"
].iloc[0]

control_rate = results.loc[
    results["experiment_group"] == "control",
    "night_orders_per_user"
].iloc[0]

lift = ((free_rate - control_rate) / control_rate) * 100

print("\nEXPERIMENT LIFT")
print("=" * 60)
print(f"Free delivery orders/user: {free_rate:.4f}")
print(f"Control orders/user:       {control_rate:.4f}")
print(f"Percentage lift:           {lift:.2f}%")

con.close()