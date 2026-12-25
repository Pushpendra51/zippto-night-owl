
-- ==================================================
-- ZIPPTO NIGHT OWL
-- Q1: Total delivered orders after cleaning
-- Period: All 16 weeks
-- ==================================================

SELECT
    COUNT(*) AS delivered_orders
FROM orders
WHERE status = 'DELIVERED';

-- Expected result: 316981



-- =====================================================
-- Q2: NET GMV BY CITY SINCE LAUNCH
-- Launch date: 28 September 2026
-- =====================================================

WITH delivered AS (
    SELECT
        order_id,
        city,
        gmv
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),

refunds AS (
    SELECT
        REGEXP_REPLACE(order_id, '-R$', '') AS original_order_id,
        gmv AS refund_gmv
    FROM orders
    WHERE status = 'REFUNDED'
)

SELECT
    d.city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(d.gmv), 2) AS gross_gmv,
    ROUND(COALESCE(SUM(r.refund_gmv), 0), 2) AS refund_gmv,
    ROUND(
        SUM(d.gmv) + COALESCE(SUM(r.refund_gmv), 0),
        2
    ) AS net_gmv
FROM delivered d
LEFT JOIN refunds r
    ON d.order_id = r.original_order_id
GROUP BY d.city
ORDER BY net_gmv DESC;


-- Q3: Night order share among delivered orders since launch

WITH launch_orders AS (
    SELECT
        EXTRACT(HOUR FROM created_at_ist) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
)
SELECT
    COUNT(*) AS total_delivered_orders,
    SUM(CASE
        WHEN order_hour >= 0 AND order_hour < 4 THEN 1
        ELSE 0
    END) AS night_orders,
    ROUND(
        100.0 * SUM(CASE
            WHEN order_hour >= 0 AND order_hour < 4 THEN 1
            ELSE 0
        END) / COUNT(*),
        2
    ) AS night_order_share_pct
FROM launch_orders;


-- Q4: Compare AOV between night and day orders since launch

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


-- Q5: On-time delivery percentage — Night vs Day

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



-- Q6: Contribution margin per order — Night vs Day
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



-- Q7: City with the most negative night CM per order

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


-- Q8: Night customer repeat rate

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
    SUM(CASE
        WHEN night_order_count >= 2 THEN 1
        ELSE 0
    END) AS repeat_night_customers,
    ROUND(
        100.0 * SUM(CASE
            WHEN night_order_count >= 2 THEN 1
            ELSE 0
        END) / COUNT(*),
        2
    ) AS night_repeat_rate_pct
FROM customer_night_orders;


-- Q9: Refund rate — Night vs Day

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


-- Q10: Duplicate order rows removed during cleaning

SELECT
    1133 AS exact_duplicate_rows,
    2569 AS additional_duplicate_rows,
    3702 AS total_duplicate_rows_removed;


-- Q11: Raw rows with UTC timestamps
SELECT
    COUNT(*) AS total_raw_rows,
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END)
        AS utc_timestamp_rows,
    SUM(CASE WHEN source_system = 'app' THEN 1 ELSE 0 END)
        AS ist_timestamp_rows
FROM read_csv_auto('data/raw/orders.csv');



-- Q12: Night orders per assigned user - free delivery experiment

WITH night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
)

SELECT
    a.experiment_group,
    COUNT(*) AS assigned_users,
    SUM(COALESCE(n.night_order_count, 0)) AS night_orders,
    ROUND(
        SUM(COALESCE(n.night_order_count, 0)) * 1.0 / COUNT(*),
        4
    ) AS night_orders_per_user
FROM experiment_assignment a
LEFT JOIN night_orders n
    ON a.customer_id = n.customer_id
GROUP BY a.experiment_group
ORDER BY a.experiment_group;