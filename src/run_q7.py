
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

night_orders AS (
    SELECT
        o.order_id,
        o.store_id,
        o.city,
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
      AND EXTRACT(HOUR FROM o.created_at_ist) < 4
),

order_costs AS (
    SELECT
        n.city,
        n.store_id,
        n.order_date,
        n.order_id,

        0.22 * (
            n.gmv - n.discount + n.refund_gmv
        ) + n.delivery_fee AS net_revenue,

        c.rider_cost_per_order AS rider_cost,

        7.00 AS packaging_cost

    FROM night_orders n
    JOIN cost_rider_by_hour c
        ON n.order_hour = c.hour
),

city_store_nights AS (
    SELECT
        s.city,
        COUNT(*) AS store_nights,
        COUNT(*) * 2300.00 AS night_store_cost
    FROM stores s
    CROSS JOIN generate_series(
        DATE '2026-09-28',
        (SELECT MAX(order_date) FROM night_orders),
        INTERVAL 1 DAY
    ) AS calendar(night_date)
    WHERE s.night_enabled = TRUE
    GROUP BY s.city
),

city_totals AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM order_costs
    GROUP BY city
)

SELECT
    t.city,
    t.night_orders,
    ROUND(t.total_net_revenue, 2) AS net_revenue,
    ROUND(t.total_rider_cost, 2) AS rider_cost,
    ROUND(t.total_packaging_cost, 2) AS packaging_cost,
    ROUND(COALESCE(s.night_store_cost, 0), 2) AS night_store_cost,

    ROUND(
        t.total_net_revenue
        - t.total_rider_cost
        - t.total_packaging_cost
        - COALESCE(s.night_store_cost, 0),
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            t.total_net_revenue
            - t.total_rider_cost
            - t.total_packaging_cost
            - COALESCE(s.night_store_cost, 0)
        ) / t.night_orders,
        2
    ) AS cm_per_night_order

FROM city_totals t
LEFT JOIN city_store_nights s
    ON t.city = s.city
ORDER BY cm_per_night_order ASC;
"""

print("Q7: NIGHT CONTRIBUTION MARGIN BY CITY")
print("=" * 75)
print(con.execute(query).df().to_string(index=False))

con.close()
