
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
        o.store_id,
        o.gmv,
        o.discount,
        o.delivery_fee,
        EXTRACT(HOUR FROM o.created_at_ist)::INTEGER AS order_hour,
        CAST(o.created_at_ist AS DATE) AS order_date,
        COALESCE(r.refund_gmv, 0) AS refund_gmv
    FROM orders o
    LEFT JOIN refunds r
        ON o.order_id = r.original_order_id
    WHERE o.status = 'DELIVERED'
      AND o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),

order_costs AS (
    SELECT
        CASE
            WHEN l.order_hour < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period,

        l.order_id,

        0.22 * (
            l.gmv - l.discount + l.refund_gmv
        ) + l.delivery_fee AS net_revenue,

        c.rider_cost_per_order AS rider_cost,

        7.00 AS packaging_cost

    FROM launch_orders l
    JOIN cost_rider_by_hour c
        ON l.order_hour = c.hour
),

store_nights AS (
    SELECT
        COUNT(*) * 2300.00 AS total_night_store_cost
    FROM stores s
    CROSS JOIN generate_series(
        DATE '2026-09-28',
        (SELECT MAX(order_date) FROM launch_orders),
        INTERVAL 1 DAY
    ) AS calendar(night_date)
    WHERE s.night_enabled = TRUE
),

period_totals AS (
    SELECT
        time_period,
        COUNT(*) AS delivered_orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM order_costs
    GROUP BY time_period
)

SELECT
    p.time_period,
    p.delivered_orders,
    ROUND(p.total_net_revenue, 2) AS net_revenue,
    ROUND(p.total_rider_cost, 2) AS rider_cost,
    ROUND(p.total_packaging_cost, 2) AS packaging_cost,

    ROUND(
        CASE
            WHEN p.time_period = 'Night'
            THEN sn.total_night_store_cost
            ELSE 0
        END,
        2
    ) AS night_store_cost,

    ROUND(
        p.total_net_revenue
        - p.total_rider_cost
        - p.total_packaging_cost
        - CASE
            WHEN p.time_period = 'Night'
            THEN sn.total_night_store_cost
            ELSE 0
          END,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            p.total_net_revenue
            - p.total_rider_cost
            - p.total_packaging_cost
            - CASE
                WHEN p.time_period = 'Night'
                THEN sn.total_night_store_cost
                ELSE 0
              END
        ) / p.delivered_orders,
        2
    ) AS contribution_margin_per_order

FROM period_totals p
CROSS JOIN store_nights sn
ORDER BY
    CASE WHEN p.time_period = 'Night' THEN 1 ELSE 2 END;
"""

print("Q6: CONTRIBUTION MARGIN — NIGHT VS DAY")
print("=" * 75)

try:
    result = con.execute(query).df()
    print(result.to_string(index=False))
finally:
    con.close()
