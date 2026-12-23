
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
WITH launch_orders AS (
    SELECT
        order_id,
        created_at_ist,
        EXTRACT(HOUR FROM created_at_ist) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
)
SELECT
    COUNT(*) AS total_delivered_orders,
    SUM(
        CASE WHEN order_hour >= 0 AND order_hour < 4
             THEN 1 ELSE 0 END
    ) AS night_orders,
    ROUND(
        100.0 * SUM(
            CASE WHEN order_hour >= 0 AND order_hour < 4
                 THEN 1 ELSE 0 END
        ) / COUNT(*),
        2
    ) AS night_order_share_pct
FROM launch_orders;
"""

print("Q3: NIGHT ORDER SHARE")
print("=" * 45)
print(con.execute(query).df().to_string(index=False))

con.close()
