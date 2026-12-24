
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM created_at_ist) < 4
    GROUP BY customer_id
)

SELECT
    COUNT(*) AS customers_with_night_orders,

    SUM(
        CASE
            WHEN night_order_count >= 2 THEN 1
            ELSE 0
        END
    ) AS repeat_night_customers,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN night_order_count >= 2 THEN 1
                ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS night_repeat_rate_pct

FROM customer_night_orders;
"""

print("Q8: NIGHT CUSTOMER REPEAT RATE")
print("=" * 55)
print(con.execute(query).df().to_string(index=False))

con.close()
