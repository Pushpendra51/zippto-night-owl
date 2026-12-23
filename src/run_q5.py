
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
WITH launch_orders AS (
    SELECT
        promised_minutes,
        delivered_minutes,
        EXTRACT(HOUR FROM created_at_ist) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),
classified_orders AS (
    SELECT
        CASE
            WHEN order_hour < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period,
        CASE
            WHEN delivered_minutes <= promised_minutes THEN 1
            ELSE 0
        END AS on_time
    FROM launch_orders
)
SELECT
    time_period,
    COUNT(*) AS total_delivered_orders,
    SUM(on_time) AS on_time_orders,
    ROUND(100.0 * SUM(on_time) / COUNT(*), 2) AS on_time_percentage
FROM classified_orders
GROUP BY time_period
ORDER BY
    CASE WHEN time_period = 'Night' THEN 1 ELSE 2 END;
"""

print("Q5: ON-TIME DELIVERY — NIGHT VS DAY")
print("=" * 55)
print(con.execute(query).df().to_string(index=False))

con.close()
