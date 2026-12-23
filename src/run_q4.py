
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
WITH launch_orders AS (
    SELECT
        gmv,
        EXTRACT(HOUR FROM created_at_ist) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
)
SELECT
    CASE
        WHEN order_hour < 4 THEN 'Night'
        ELSE 'Day'
    END AS time_period,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM launch_orders
GROUP BY time_period
ORDER BY
    CASE WHEN time_period = 'Night' THEN 1 ELSE 2 END;
"""

print("Q4: AOV COMPARISON — NIGHT VS DAY")
print("=" * 55)
print(con.execute(query).df().to_string(index=False))

con.close()
