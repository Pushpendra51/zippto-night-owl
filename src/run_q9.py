
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
WITH refunds AS (
    SELECT
        REGEXP_REPLACE(order_id, '-R$', '') AS original_order_id,
        SUM(gmv) AS refund_gmv
    FROM orders
    WHERE status = 'REFUNDED'
    GROUP BY original_order_id
),

launch_orders AS (
    SELECT
        o.order_id,
        o.gmv,
        EXTRACT(HOUR FROM o.created_at_ist)::INTEGER AS order_hour,
        COALESCE(r.refund_gmv, 0) AS refund_gmv
    FROM orders o
    LEFT JOIN refunds r
        ON o.order_id = r.original_order_id
    WHERE o.status = 'DELIVERED'
      AND o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),

classified_orders AS (
    SELECT
        CASE
            WHEN order_hour < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period,
        gmv,
        refund_gmv
    FROM launch_orders
)

SELECT
    time_period,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(ABS(SUM(refund_gmv)), 2) AS refunded_gmv,
    ROUND(
        100.0 * ABS(SUM(refund_gmv)) / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_rate_pct
FROM classified_orders
GROUP BY time_period
ORDER BY
    CASE WHEN time_period = 'Night' THEN 1 ELSE 2 END;
"""

print("Q9: REFUND RATE — NIGHT VS DAY")
print("=" * 65)
print(con.execute(query).df().to_string(index=False))

con.close()
